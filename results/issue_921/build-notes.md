# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 8

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893", the
bundle's `stack-base-tip`). "new `file:line`" is a line in the patched tree; "v7 `file:line`"
is a line in iteration 7's tree (the lines the sign-off cites). Paths are under
`template/src/pdca_harness/` unless shown.

This iteration starts from iteration 7's patch (`iteration-v7/patch.diff`, applied as is; it
applied cleanly to `8268424`) and fixes the one item the human listed at sign-off, in place,
with regression tests that are red against iteration 7's code. Nothing the round-7 review
passed is reworked. A summary of the whole design is at the end so these notes stand alone.

## What changed (the sign-off item)

**A live round's gate read that failed closed was routed to auto-iterate.** When
`worktree.for_gate` / `rebuild_for_gate` refuse a live round (`_refuse_round_in_place`,
v7 `worktree.py:294`, `:681`; worktrees off, `_refuse_round_without_worktree`; or a record
with no usable `pinned_head`, v7 `worktree.py:138` → the failed reset at `:310`),
`gates._run_checks` turned the `WorktreeError` into the generic "C4 Verification (worktree
mismatch)" row with `element = "C4"` and no `stops_rebuilds` (v7 `gates.py:378-384`).
`assemble._failed_gating_items` (v7 `assemble.py:812`) tagged it IMPL, auto-iterate wrote an
`iterate-do`, archived the round's attempt to `iteration-v2/`, and every later Do failed closed
in `worktree.ensure` (v7 `:414`, or the `rev-parse --verify` check at `:426`). P was left
PLANNED with no `patch.diff`; the human never got the round's SUMMARY.

- The row now carries `stops_rebuilds: true` when `remark_round.live(bundle)` (new
  `gates.py:388-397`, comment `:380-387`), the same mark iteration 6 put on the round's failed
  head check (new `gates.py:593`). From there the existing path does the rest, unchanged:
  `_failed_gating_items` makes the row HUMAN and keeps the mark (new `assemble.py:815-817`),
  `autoiterate.eligible` declines on it (new `autoiterate.py:235`), and
  `flow._maybe_auto_iterate` prints one "not auto-iterating: …" line naming it (new
  `flow.py:362`). The round stays at AWAITING_SIGNOFF and its SUMMARY.md reaches the human.
- An ordinary bundle's row is unchanged (no mark, IMPL, 160-character reason).
- For a live round the row's reason keeps up to 400 characters instead of 160 (new
  `gates.py:393`), the room the head-check row already has (`gates.py:591`). See "Calls I
  made".
- Measured (`.cache/it8-probe-row.log`, from `.cache/it8_probe_row.py`): with the target
  checkout lost after the round's Do, §6 of the round's SUMMARY.md holds the standing
  Validation row and one HUMAN row, "C4 Verification (worktree mismatch) FAILED (gating) —
  issue_50: its target checkout cannot be resolved (…). A remark round is built and gated
  only on its PR's head in a worktree, never in place; failing closed (the round stays live).
  Fix the worktree, then re-run."; stderr has one "not auto-iterating" line with the same
  text; one round build; P ends DISCONTINUED (the human's choice in the fixture). With the
  record's `pinned_head` lost: the same, with "could not reset … to '<no usable pinned_head
  in remark-round.json>' before the gate read".

Comments, docstrings and docs that said only the head check stops the loop now name the gate
read too: `assemble.py:57-63`, `:807-810`; `autoiterate.py:36-41`, `:225-228`;
`flow.py:314-316`, `:357-360`; `remark_round.py:52-53`; `worktree.py:83-85`, `:101-103`;
`docs/07-crosscutting.md:535-539` (the auto-iterate stops) and `:1168-1170` (the merge-mode
bullet); `template/pdca.toml.jinja:74-77` (the `auto_iterate` comment); the test file's module
docstring (`:20-21`).

## Calls I made (for the human to check)

- **The mark applies to every gate-read refusal of a live round, not only the round
  refusals.** This is the fix the sign-off wrote first and both reviews proposed ("when
  `remark_round.live(bundle)`, mark that row"). Its edge: a live round whose lane is busy,
  whose `patch.diff` carries a submodule gitlink, or whose `patch.diff` does not apply on
  `pinned_head` (`worktree.py:322-342`) also goes to the human instead of auto-iterating, though
  a rebuild might clear those. The human can still pick `iterate-do`; nothing is lost but one
  automatic rebuild in a rare case. For a round a non-applying patch is a builder defect (or
  a hand edit of `patch.diff`): `pinned_head` is a fixed commit, so the patch cannot drift
  the way it can on a moving `origin/main`.
  - The alternative the sign-off offered in brackets, "give round refusals their own HUMAN
    row", costs more. Sketch: a `RoundRefusal(WorktreeError)` subclass (+3 lines); raise it
    in `_refuse_round_without_worktree` and `_refuse_round_in_place` (2 lines changed); a new
    `rev-parse --verify` of `base_ref` in `rebuild_for_gate` for a live round, raising it,
    because the unusable-`pinned_head` path the sign-off names fails in the generic reset
    branch, not in a round refusal (+4 lines); the reset/create failures of a usable
    `pinned_head` raise it too, since `ensure` refuses those for a round as well (2 lines
    changed); and `isinstance(exc, worktree.RoundRefusal)` in gates (+2 lines). About 13 code
    lines touched in two modules (9 new, 4 changed), against 5 in one module for the mark (4
    new, 1 changed), plus a new exception type, and every refusal site has to remember to use
    it, or a round refusal slips back to IMPL. I kept the smaller one.
- **The 400-character reason for a live round's row goes past "mark the row".** Before, the
  reason was cut at 160 characters (v7 `gates.py:383`). That was fine while the row was a
  builder's IMPL item, but now the human acts on it, and both round refusals are longer: the
  no-target one is 270 characters and was cut at "gated only on its", dropping "never in
  place" and the way out "Fix the worktree, then re-run."; the worktrees-off one is 245 and
  lost "turn [driver].worktree back on, then re-run". The head-check row already keeps 400 so
  §6 shows its way out (`gates.py:587-591`), so I gave this row the same. Cost: one expression
  (`[:400 if in_round else 160]`). If you don't want it, put back `[:160]`; the case
  `test_q_a_target_checkout_lost_after_the_rounds_do_is_handed_over_not_rebuilt` then fails
  on "'never in place' not found" (measured: `.cache/it8-mut-160.log`).
- **Two regressions, not one.** The sign-off asks for the target checkout going missing after
  the round's Do; it also names the unusable-`pinned_head` path as a second trigger. That one
  reaches the row through a different `WorktreeError` (the generic reset failure, not
  `_refuse_round_in_place`), so I added a second case for it (a 3-line case and a 5-line
  helper).
- **Left alone (not in the sign-off):**
  - The head-check row takes the C4 row's own `gating` (`gates.py:592`). The adversary noted
    that an instance with a non-gating C4 row would get a non-gating head check; the shipped
    template keeps C4 gating. Not tagged, not asked.
  - `rebuild_for_gate`'s `not cfg.worktree` branch (`worktree.py:294-295`) still returns None
    for a live round; its only caller, `for_gate`, refuses that case first (`:680-682`).
  - `template/tests/test_autoiterate.py:10` still says "Exactly two things stop the loop"
    about that file's #264/#409 scope; iteration 7 left it for the same reason.
- **Size.** 250,361 bytes of patch (iteration 7: 245,363), 22 files (no new file). This
  iteration over iteration 7: production +50/−24 lines in 6 files, of which 10 added and 5
  removed lines are code, all in `gates.py` (the rest are comments and docstrings); docs
  +8/−4; `pdca.toml.jinja` +4/−4; tests +36/−5 (59 → 61 cases).

## Tests

Two new cases in `template/tests/test_merge_remark_round_open.py` (61 cases now), placed beside
iteration 7's unresolved-target case, with two small helpers (`_checkout_lost` `:1663`,
`_pinned_head_lost` `:1667`). They reuse iteration 7's `_head_lost_with_auto_iterate_on`
(`:669`: auto-iterate on, `max_auto_iters = 3`, `max_passes = 6`, the human discontinues at
the round's sign-off) and `_built_once_and_handed_over` (`:681`); only those helpers'
docstrings changed. The file still imports only modules, never a symbol the change adds.

| Case | What it asserts | Red against iteration 7's code because |
|---|---|---|
| `test_q_a_target_checkout_lost_after_the_rounds_do_is_handed_over_not_rebuilt` (`:1673`): after the round's Do, `repo_checkouts["org/repo"]` points at a path with no checkout (the review's probe) | exactly one round build; no `iteration-v2/`; no `auto-iterate.json`; no "auto-iterate 1/" and no "size backstop" on stderr or in the round's SUMMARY; the round reached its sign-off once, at AWAITING_SIGNOFF; §6 has exactly one "FAILED (gating)" row naming "issue_50: its target checkout cannot be resolved", HUMAN by the real `collect_needs_human`; exactly one "flow: issue_50 — not auto-iterating:" line naming it; P ends DISCONTINUED (the human's choice); the row is the "C4 Verification (worktree mismatch)" row and shows "never in place" and "Fix the worktree, then re-run." | `iteration-v2/` exists: the log shows "auto-iterate 1/3: rebuilding for 1 implementation-level finding(s)", then two "build/check failed (WorktreeError: …)" passes, P left PLANNED (`.cache/it8-red-v7.log`) |
| `test_q_a_pinned_head_lost_after_the_rounds_do_is_handed_over_not_rebuilt` (`:1683`): after the round's Do, the record's `pinned_head` is rewritten to "not a commit" | every assertion of the shared helper `_built_once_and_handed_over` (the row above, up to "P ends DISCONTINUED"), naming "no usable pinned_head in remark-round.json" | the same: auto-iterate 1/3, then Do fails on "base ref '<no usable pinned_head in remark-round.json>' does not resolve" |

## Runs

Quick runs used the command the C4 gate itself runs for this test (`cd template &&
PYTHONPATH=src python3 -m unittest tests.test_merge_remark_round_open`, the driver-suite runner
`docs/INTEGRATION.md` §3 names), each under `timeout`, with the ambient `PDCA_*` variables
removed. The gates were the project's own scripts from the instance root, each under `timeout
3600` (the configured `default_timeout_secs`), with `PDCA_BUNDLE` = this bundle and
`PDCA_WORKTREE` = the worktree. Logs are in the worktree's git-ignored `.cache/`.

- **Red against iteration 7's code** (a clean export of iteration 7's `template/`, this
  iteration's test file copied in): `Ran 61 tests … FAILED (failures=2)`, exactly the two new
  cases, both on `iteration-v2` existing (`.cache/it8-red-v7-file.log`; the two cases alone:
  `.cache/it8-red-v7.log`).
- **Green:** `Ran 61 tests … OK` (`.cache/it8-file-green.log`; the two cases alone:
  `.cache/it8-green-new.log`).
- **Mutation, 160-character cut kept:** the target-checkout case fails on "'never in place'
  not found"; the pinned-head case passes (its reason is short) (`.cache/it8-mut-160.log`).
- **C4** (`engine/scripts/run-verify.sh`, on the final patch): green leg `Ran 61 tests … OK`;
  red leg (every production hunk reverted to the base) `Ran 61 tests … FAILED (failures=52,
  errors=6)`; `PDCA-EVIDENCE: C4 PASS — red without the fix, green with it`
  (`.cache/it8-c4.log`). By test method 54 of 61 are red, both new cases among them; the 7 that
  stay green are the same "no round opens" cases as in iterations 6 and 7 (f ×2, j ×3, p ×2),
  which the base also satisfies. The worktree was clean against HEAD afterwards.
- **T3** (`engine/scripts/run-suite.sh`): root suite (render + `copier update`) `Ran 52
  tests … OK`; driver suite `Ran 3042 tests … OK (skipped=2)` (3040 in iteration 7, plus the
  2 new cases). That covers `test_merge.py`, `test_merge_review_remarks.py`,
  `test_overflow.py` (which reads an ordinary bundle's worktree-mismatch row) and the flow
  suites (`.cache/it8-t3.log`).
- **T2** (`engine/scripts/run-docs-check.sh`): `docs lint clean, site render + link audit
  clean` (`.cache/it8-t2.log`).
- **C5** (`engine/scripts/run-prod-path.py`): `1 added driver-suite test(s) import the
  production package 'pdca_harness'` (`.cache/it8-c5.log`).
- **Formatter / hooks:** the target configures none (no pre-commit config, no
  `core.hooksPath`, only `.sample` hooks in the common git dir, no Python linter config and no
  lint job in `.github/workflows/`; ruff, pyflakes, flake8 and black are not installed). By the
  repo's own conventions, over this iteration's lines: none over 100 characters, no trailing
  whitespace, no tabs, `git diff --check` clean over the whole patch; the touched modules and
  the test file compile. No import was added at module level (the one new import is the lazy
  `from . import remark_round` at `gates.py:388`, used on the next line).
- **Patch:** `git diff 8268424` in the worktree is byte-equal to `patch.diff` (250,361 bytes,
  sha256 `f3c3d7dbf1ca1974…`). On a clean export of `8268424`, with git's repository
  discovery blocked (`GIT_CEILING_DIRECTORIES`; inside another repository `git apply`
  silently skips paths outside the current directory, so a check there proves nothing),
  `git apply --check` passes and the applied tree is identical to the patched tree (`diff -r`
  exit 0, `.cache/it8-fresh/`). The bundle's `test_merge_remark_round_open.py` is byte-equal
  to the one in the patch.

## Refuting my own test

- **(a) Genuine red? Yes.** With iteration 7's production code (the rejected approach) and
  the final test file, both new cases fail, on their own defect: the round is archived to
  `iteration-v2/` by "auto-iterate 1/3" and every later Do fails closed, so the round never
  reaches its sign-off. The other 59 cases pass there, so the red is this fix's alone. With
  every production hunk reverted (C4's red leg), both are red as well. The 400-character part
  is pinned separately: keeping the 160 cut makes the target-checkout case fail.
- **(b) Production path? Yes.** Both cases run `flow.flow_ids` → the real `merge.merge_wave`
  and `remark_round.open_round` → the real Do worktree on `pinned_head` → the real
  `gates.run_gates` → `worktree.for_gate` / `rebuild_for_gate` raising for real →
  `gates._run_checks`'s new branch → the real `assemble.assemble_summary` /
  `collect_needs_human` → `flow._maybe_auto_iterate` → `autoiterate.eligible`. Stubbed, as in
  every earlier iteration: the model leaves (builder, reviewer, sign-off),
  `flow._publish_bundle` (it cuts and pushes to the real bare origin), `publish.draft_texts`
  and `gh`.
- **(c) Fixture includes the fault? Yes.** The target checkout really is unresolvable at the
  round's Check (the config points at a path with no git checkout, the review's own probe),
  or the record really names no usable commit, and auto-iterate is really on with room for
  three rebuilds. On iteration 7's code the same fixture fires auto-iterate and leaves P
  PLANNED with no `patch.diff` (`.cache/it8-red-v7.log`), exactly the review's probe result.

## Housekeeping

- Read beyond the brief, as the carry-forward points there: `iteration-v7/patch.diff`
  (applied as the starting point), `iteration-v7/build-notes.md`, `session-carry-forward`,
  `size-signal.json`, `check-review.md` and the two advisory reviews, for the finding behind
  the sign-off item.
- Temporary local commits (iteration 7's patch, then this iteration's work) kept the work
  safe while I ran iteration 7's code against the new tests and while the gates ran (the root
  suite renders the template from the worktree's committed HEAD). HEAD is back at `8268424`
  with every change uncommitted (`git reset --mixed`; the two new files are intent-to-add so
  `git diff` shows them). Nothing was pushed or opened.
- Scratch work is in the worktree's git-ignored `.cache/`: `it8_probe_row.py` and its log,
  `it8-v7/` (a clean export of iteration 7's `template/` with the new test file), `it8-mut/`
  (this iteration's `template/` with the 160 cut put back), `it8-fresh/` (a clean export of
  the base for `git apply --check`), and the logs named above. Nothing was deleted; no remove
  command was run.

## The design (iterations 1–7, with this iteration's change)

A module, `remark_round.py`, holds the round logic. It imports only `state` and `config` at
load, because `worktree`, `gates`, `merge`, `merged`, `cleanup` and `revert` read it.

- **Trigger** — `flow._drive_and_act`'s merge branch: `merge.merge_wave` gains a `stopped`
  collector so the caller learns the one bundle this call stopped on; only that bundle goes
  to `remark_round.open_round`, with whether this run pushed it and the passes left in the
  run's pool. Dry runs never reach it.
- **Eligibility** — the thread query reads `authorAssociation` (recorded as `association`);
  exactly OWNER / MEMBER / COLLABORATOR count.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; a
  collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator id new to
  the record; P pushed this run; `[driver].worktree` on; a pass left; `origin/<branch>`
  fetches (`pinned_head`); that head holds only what this run pushed, with at most the base
  merged in, each merge on it the clean merge of its parents. The reopen snapshots the
  deferred ledger, the plan-advisory record, the round record and `brief.md`, runs
  iterate-do's pre-archive steps and `_archive_iteration`, then writes the record and the
  carry-forward; any failure or interrupt puts every file back.
  `_carry_forward_into_brief` is never called.
- **Build base** — first rung of `worktree._target`: a live round returns `pinned_head`;
  with worktrees off, `ensure` and `for_gate` fail closed, and so does every in-place
  fallback of `ensure`, `for_gate` and `rebuild_for_gate`.
- **Builder prompt** — `builder_notice`, from the record.
- **Verifier base** — rung 0 in `gates._run_one`: fetch `origin/<branch>`, fail the row with
  "PR head moved: <pinned> -> <now>; this round is out of date: discontinue it … and
  re-run" or "PR head unreadable: …", else `PDCA_BASE=origin/<branch>`. A failed row is
  marked `stops_rebuilds`: a HUMAN §6 item that stops auto-iterate.
- **Gate read** — a live round's gate read that fails closed (`WorktreeError` from
  `for_gate`) gives the "worktree mismatch" row marked `stops_rebuilds` too, with room for the
  refusal's way out (this iteration).
- **drift** — target base + each `contribution` archive in order + `patch.diff`; never
  fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's own §6 rows to
  `record_reply_plan`, which records `verdict` + `reply` per thread and shows them before §9,
  every line-ending character escaped; changed files come from `git apply --numstat -z`, a
  reversed-pass name only for a rename's source.
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems`; `_contribcheck`
  checks replies before its no-fix return.
- **Holds** — `publish.publish` refuses first; the wave loop names and holds every
  live-round bundle it drove, publishing or not; `_merge_one` refuses before its no-fix
  return; `merged.is_merged` / `merged_into` read a live round as not merged; `_runnable`
  holds its dependents, publishing or not; `cleanup` reports it and `revert` refuses it;
  `pdca signoff` exits non-zero on an accepted or discontinued round; `_merge_way_out` and
  `_terminal_hint` give the round line, any terminal state; a skipped terminal round bundle
  is held as `"round"` in `flow_ids`. An accepted round's line says how the round ends.
- **Auto-iterate** — three stops while IMPL work remains: the size backstop, a
  `stops_rebuilds` row (the round's failed head check, and since this iteration its failed
  gate read), and `max_auto_iters`.
- **Size backstop** — an archive whose §9 is an accept is not a spent round.
- **Config / state / docs** — `[driver].remark_rounds` (warn and fall back to 0, like
  `merge_wait_secs`); `REMARK_ROUND` in `CYCLE_EVIDENCE_ONLY`, `REMARK_RESPONSES` in
  `DOWNSTREAM_OF_BRIEF`; `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.

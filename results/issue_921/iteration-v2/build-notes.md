# Build notes — #921 merge-mode remark round: open and build (stage 1 of #840), iteration 2

Target: eduralph/pdca-harness @ main, built in the worktree off the stacked base
`pdca-integration/main-r779a4b382b38` (HEAD `8268424`, "pdca-integrate: issue_893"; the
bundle's `stack-base-tip`). "base `file:line`" means a line on `8268424`; "new `file:line`"
means a line in the patched tree. The brief cites plain `main`; the integration base shifts
some lines (e.g. the brief's `flow.py:3471-3477` is base `flow.py:3505-3511`).

This iteration starts from iteration 1's patch (`iteration-v1/patch.diff`, applied as is) and
fixes the six findings in the brief's carry-forward. The design is unchanged; it is summarised
at the end so these notes stand alone.

## What changed in iteration 2 (one entry per carry-forward finding)

1. **Changed-file detection (C5).** Iteration 1's `touched_paths` read every adjacent
   `---`/`+++` pair, inside hunks too, and never undid Git's quoting. It is gone. The reply
   plan now reads the files `patch.diff` changes through `waves.diff_files` (base
   `waves.py:476`), the reader the overlap audit already uses — the prior art the reviewer
   named. It reads only `diff --git` header lines (a hunk line always starts with ` `, `+`,
   `-` or `\`, so a header cannot occur inside a hunk), undoes C-quoting
   (`waves._header_paths`/`_unquote_c`, base `waves.py:442`, `:413`) and returns both sides of
   a rename. New `remark_round._changed_files` (new `remark_round.py:524-535`), called from
   `record_reply_plan` (new `remark_round.py:573`).
2. **T4 on an empty delta (T5).** `cli._contribcheck` returned 0 for an empty `patch.diff`
   (base `cli.py:1268-1269`) before it ever read the replies. The reply check now runs first
   (new `cli.py:1269-1281`): replies that break the rules fail the gate whether the patch is
   empty or the PR body is not drafted yet; only then does the no-fix return apply.
3. **An empty delta released P's dependents.** Three places read "COMPLETE + empty
   `patch.diff`" as a close/no-fix. Each now skips that reading for a live round:
   - `merge._merge_one`: the live-round refusal moved above the empty-patch return (base
     `merge.py:772-773` → new `merge.py:785-796`, then the return).
   - `merged.is_merged` (base `merged.py:67-69` → new `merged.py:69-72`) and
     `merged.merged_into` (base `merged.py:108-109` → new `merged.py:112-113`): the no-fix
     shortcut does not apply; the PR's state decides, as for any published bundle. Docstrings
     say why.
   - `drift.check_bundle` (base `drift.py:78-79` → new `drift.py:90-95`, `:51-52`, `:127`):
     not in the finding, but the same defect — a round with an empty delta returned `None`,
     so the archives on its PR were never checked (Plan decision 3). It now applies the
     `contribution` archives and stops there (`_applies_to_base` takes `patch=None`).
4. **Non-ASCII paths** — fixed by item 1 (`"a/caf\303\251.py"` reads as `café.py`).
5. **Rollback missed brief.md and Ctrl-C.** The reopen (new `remark_round.py:283-337`) now
   snapshots four files before it changes anything — the deferred ledger, the plan-advisory
   record, `remark-round.json` and `brief.md` (new `:290-296`) — and runs every step inside
   one `try … except BaseException` (new `:299-337`). On any failure it puts back the moved
   files and all four files (`_undo`, new `:405-415`), then returns "remark round not
   opened: <step> failed (…); every file it had moved or written is back as it was". On a
   `KeyboardInterrupt`/`SystemExit` it does the same, prints that line (with "was
   interrupted") and re-raises, so Ctrl-C still stops the run.
   - `_restore` (new `:358-384`) cuts an appended-to file (the brief) back to its old length
     with `os.truncate`, which needs no free space — the append may have failed with
     ENOSPC. Any other file is replaced whole through a temp file and `os.replace`, so a
     failed restore never leaves it half-written (iteration 1's `write_bytes` truncated
     first). A failed restore is named in the line instead of being swallowed.
   - `_snapshot` (new `:349-355`) now raises for a file that exists but cannot be read
     (iteration 1 returned `None`, and the undo would then have DELETED that file); the
     reopen then stops before moving anything.
   - The record is snapshotted too, so a later round (once #923 can reach one) that fails
     after writing it gets the old record back rather than losing it. Iteration 1 called
     `unlink` on it.
   - `driver._archive_iteration` now records each move just before it is tried (base
     `driver.py:494` → new `driver.py:503-505`), and `_move_back` (new
     `remark_round.py:387-402`) skips entries whose destination does not exist. So a Ctrl-C
     that lands between a rename and the line after it still has that file moved back.
     Only callers that pass `moved` see the change (just the reopen).
   - `_write` (new `:131-141`) also removes its temp file on an interrupt.
6. **Pre-archive steps outside the `try`.** `driver._retire_cleared_deferrals`,
   `driver._carry_plan_advisory_ticks` and `driver._next_iteration_no` now run inside it
   (new `remark_round.py:300-302`); what they wrote is put back from the snapshots.

Docs: `docs/07-crosscutting.md` (the round paragraph, new `:1131-1133`) now says an empty
`patch.diff` from a round is no no-fix close and a dependent still waits for the PR.

## Calls I made (for the human to check)

- **A live round's PR still decides for a dependent** (item 3). The reviewer's fix was "stop
  the no-fix shortcut from applying to a live round", and I did exactly that. The stricter
  alternative — a live round never counts as merged, even when its PR reads MERGED — would
  hold Q even after a human merged P's PR by hand. That is a policy change the brief does not
  make (it never says a hand-merged PR stops releasing dependents), so I left it out. Cost of
  the stricter one, for the record: one more `if remark_round.live(d): return False` in each of
  `is_merged` and `merged_into` (2 lines + docstrings).
- **drift on an empty delta** (item 3): fixed in the same pass because it is the same defect
  (empty delta read as no-fix) and Plan decision 3 says drift checks base + contribution +
  `patch.diff`. About 10 changed lines in `drift.py` (half of them comments), covered by
  the empty-delta case.
- **Mnemonic or missing diff prefixes.** `waves.diff_files` needs `a/` `b/` prefixes. A builder
  whose git config sets `diff.mnemonicPrefix` (`i/`, `w/`) or `diff.noprefix` would get every
  thread `declined`: the safe direction (nothing is claimed fixed), visible in the reply plan,
  and the same limit the overlap audit already has. I did not widen `waves`' parser, which
  other callers share.
- **SIGKILL / power loss mid-reopen** is not covered (only Python-level interrupts are). A kill
  between the archive and the record write would leave P at PLANNED with no record. Iterate-do
  has the same window (`_archive_iteration` is not atomic). Closing it would mean writing the
  record before the archive, which the brief forbids ("only after the archive succeeds").
- Unchanged from iteration 1 (still open for the human): `_merge_one` refusing a live round;
  the builder prompt's round notice; the T4 reply rules (non-empty, one line, ≤ 500 chars, so
  a missing reply fails T4); missing responses file → every thread declined even if a §6 row
  names it; extra record fields `url` and `round`; 838's STOP line printing before the round
  lines; the `round` hold on a skipped COMPLETE id; leg (b) driven through a stubbed
  `merge_wave` (unreachable through the real `_merge_one` in this child).

## Rejected alternatives, with their cost

- **`git apply --numstat -z`** to list changed paths (the reviewer's second suggestion). Probe
  (stdin patches, no files): it decodes `café.py` and ignores hunk bodies, but (1) run from a
  subdirectory of any repository it silently drops every path outside that subdirectory — run
  from `template/` it printed nothing for a patch on `a.py`; the bundle directory is inside the
  instance's repository, so a neutral cwd would be needed; and (2) its numstat names only the
  NEW side of a rename (`0 0 new name.py`), so a thread on the old path would read as untouched.
  `waves.diff_files` has neither problem and is already the codebase's one reader.
- **A new hunk-counting parser** for non-git unified diffs: ~40 lines that duplicate what
  `waves` does for git diffs, for a format this harness's builder does not write (it writes
  `git diff`). A non-git diff now gives no changed files, so every thread is declined — safe.
- **Restoring the brief with `write_bytes`** (iteration 1's `_restore`): opens with truncation,
  so on a full disk a failed rewrite leaves the brief empty or cut. `os.truncate` to the old
  length needs no space; 3 lines.

## Tests

New cases in `template/tests/test_merge_remark_round_open.py` (33 cases now, 27 before):

- `test_e_changed_files_are_read_from_the_diff_headers_with_git_quoting_undone` — the
  reviewer's repro, end to end: the round edits `café.py` (header is
  `diff --git "a/caf\303\251.py" "b/caf\303\251.py"`) and turns `-- b.py` into `++ b.py` in
  `notes.sql`; both responses say addressed. T1 (café.py) → addressed, T2 (b.py) → declined.
  The builder stub pins `core.quotePath=true` so a host config cannot hide the quoting.
- `test_e_a_round_that_changed_nothing_keeps_p_unmerged_and_q_unbuilt` — the reviewer's
  probe: empty delta, both declined, round left at AWAITING_SIGNOFF, accepted on a re-run of
  `[P, Q]`: no `gh pr merge`, no push, Q not built; `merged.merged_into` and `is_merged` read
  False; a third run holds Q with the round line and no `pdca publish`; `drift.check_bundle`
  returns `ok` on `origin/main`.
- `test_k_t4_checks_the_replies_of_a_round_that_changed_nothing` — empty delta and a two-line
  reply: `cli._contribcheck` (the gate's entry point) returns 1 naming T1; with one-line
  replies it returns 0. Leg (k) also checks the entry point now, not just
  `contribution_problems`.
- `test_g_a_carry_forward_that_fails_part_way_leaves_the_brief_as_it_was` — half the round's
  block is written, then ENOSPC: brief.md byte-equal to before, no record, files back, P
  COMPLETE.
- `test_g_an_interrupt_during_the_archive_is_put_back_and_still_stops_the_run` — a
  KeyboardInterrupt raised just AFTER `SUMMARY.md` is moved: it still propagates out of
  `flow.flow_ids`, every file is back (SUMMARY.md included), no record, one "was interrupted"
  line.
- `test_g_a_pre_archive_step_that_fails_is_put_back_too` — the real
  `_retire_cleared_deferrals` runs and changes the ledger, then `_carry_plan_advisory_ticks`
  writes a half record and raises: ledger byte-equal to before, no plan-advisory record, no
  round, one "not opened" line, the run stops as 838 leaves it.

Runs (all through the project's own commands, each under `timeout`):

- **C4, the project's verifier** (`engine/scripts/run-verify.sh` from the instance root,
  `PDCA_BUNDLE` = this bundle, `PDCA_WORKTREE` = the worktree, `timeout 1200`), on the final
  `patch.diff`: green leg `Ran 33 tests … OK`; red leg (production hunks reverted)
  `Ran 33 tests … FAILED (failures=25, errors=5)`; `PDCA-EVIDENCE: C4 PASS — red without the
  fix, green with it`. 26 of the 33 cases are red without the fix (the 30 entries include
  the 4 sub-tests of leg (i)); the 7 that stay green are the "no round must open" legs —
  (f) ×2, (j) ×3, (p) ×2 — which the base also satisfies. After the run the worktree was
  checked byte-equal to `patch.diff` (`git diff | cmp - patch.diff`).
- **Red against iteration 1's code** (the rejected approach): with only the production code
  swapped back to `iteration-v1/patch.diff` and the new test file kept, the 6 new cases all
  fail, each on the defect it targets — the empty-delta case on
  `git push -q -f origin fix/60` (Q pushed), the path case on
  `{'T1': 'declined', 'T2': 'addressed'}` (the reviewer's exact repro), the carry-forward
  case on a brief that kept the half block, the pre-archive case on the `RuntimeError`
  escaping, the interrupt case on `patch.diff` missing from the top level, and the T4 case
  on `0 != 1`. (Leg (g)'s old case also fails there, on the message wording I changed.)
  Swapped back afterwards; worktree byte-equal to `patch.diff` again.
- **Offline driver suite** (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, the T3 command): `Ran 3014 tests … OK (skipped=2)` (3008 in iteration 1, plus the 6
  new cases). Run again on the final code, after the two docstring edits: `Ran 3014 tests
  in 142.171s … OK (skipped=2)`. That covers `test_merge.py`, `test_merge_review_remarks.py`
  and the flow suites the brief's leg (l) names.
- **Root suites with copier** (`.venv/bin/python3 -m unittest discover -s tests` at the repo
  root, as `run-suite.sh` runs it): `Ran 52 tests … OK`, nothing skipped. It started before
  two docstring-only edits (in `cli._contribcheck` and `merged.merged_into`); the root suite
  renders the template and runs `copier update`, which a docstring cannot change.
- **Docs** (`engine/scripts/run-docs-check.sh`, the T2 gate): `docs lint clean, site render +
  link audit clean`.
- **Formatter / hooks**: the target configures none (no pre-commit config, no `core.hooksPath`,
  no hooks installed; CONTRIBUTING.md asks only for DCO sign-off, which publish adds). Every
  added Python line is ≤ 100 characters, the files' style; no trailing whitespace. The one
  longer added line is a Markdown table row in `docs/09-configuration-reference.md`, like
  its neighbours.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverted every production hunk and 26 of 33
  cases went red (25 failures, 5 errors; the errors are the test reading a
  `remark-round.json` the base never writes — the test ran, it did not fail to load, which
  the runner checks for). Separately, the 6 new cases go red against iteration 1's code, each
  on the defect the carry-forward names (see "Runs" above), so they bind this iteration's
  fixes, not just the feature as a whole.
- **(b) Production path? Yes.** Every case runs `flow.flow_ids` → the real
  `_drive_and_act`, `merge.merge_wave` / `_merge_one`, `merged.merged_into`,
  `flow._runnable` / `_merge_way_out`, `driver.advance` / `_archive_iteration`,
  `remark_round.open_round`, `assemble` → `record_reply_plan` → `waves.diff_files`, real git
  worktrees and the real gate runner. The T4 cases call `cli._contribcheck`, the function the
  `pdca contribcheck` gate row runs; drift calls `drift.check_bundle`. Stubbed: the three
  model leaves (the builder stub edits the real worktree and writes its real `git diff`),
  `flow._publish_bundle` (cuts, commits and pushes to the real bare origin),
  `publish.draft_texts`, and `gh`. Legs (b) and (p, other PR) also stub `merge_wave`, as in
  iteration 1.
- **(c) Fixture includes the fault? Yes.** The empty delta is a real round whose builder
  changed nothing, so `git diff` really is empty. `café.py` is a real file in the real repo,
  and its quoted header comes from real `git diff` output; the `--- b.py` / `+++ b.py` lines
  are a real hunk of `notes.sql`. The ENOSPC case really writes half the block into brief.md
  before raising. The interrupt is raised right after a real rename of `SUMMARY.md` into the
  archive. The failing pre-archive step runs after the real `_retire_cleared_deferrals` has
  really rewritten the ledger (the case asserts it changed), and it really writes a half
  file.

## Housekeeping

- Read beyond the brief: `iteration-v1/patch.diff` and `iteration-v1/build-notes.md` (the
  carry-forward points at them), and the two findings in `iteration-v1/check-review.md` that
  the carry-forward cites, to see the reviewer's exact repro (it names `waves.py:442`/`:475`
  as prior art). The repro logs it cites (`review-evidence/…`) are not on disk.
- Once I sent a verifier run's output to `results/issue_921/.c4-stderr.tmp`. I moved that
  file into the worktree's git-ignored `.cache/` (no delete); later run logs went there too
  (`.cache/c4-run.log`, `.cache/driver-suite.log`). Nothing else was written outside the
  worktree and the bundle; the project's own test and gate scripts made and removed their
  own temp directories.
- `git add -N` keeps the two new files intent-to-add in the worktree index, so `git diff`
  includes them in `patch.diff`. HEAD is still `8268424`. Nothing was committed, pushed or
  opened.
- A copy of the test is in the bundle as `test_merge_remark_round_open.py` (it replaces
  iteration 1's copy), byte-equal to the one in the patch.

## The design (from iteration 1, unchanged)

A new module, `template/src/pdca_harness/remark_round.py`, holds the round logic. It imports
only `state` and `config` at load, because `worktree`, `gates`, `merge` and now `merged` read
it.

- **Trigger** — `flow._drive_and_act`'s merge branch (base `flow.py:3505-3511`; new
  `flow.py:3533-3561`). `merge.merge_wave` gains a `stopped` collector (new
  `merge.py:161-183`) so the caller learns the one bundle this call stopped on; only that
  bundle goes to `remark_round.open_round` (new `remark_round.py:219`). Dry runs never reach
  it.
- **Eligibility** — the thread query reads `authorAssociation` (new `merge.py:557`), recorded
  as `association` (new `merge.py:637`); `_eligible` (new `remark_round.py:146`) accepts
  exactly OWNER / MEMBER / COLLABORATOR.
- **open_round** checks, in order, before anything moves: rounds on; P's
  `merge-remarks.json` names the `pr_url` of its `publish.json`; non-empty `threads`; at least
  one collaborator thread; rounds left ("remark rounds exhausted …"); a collaborator id new to
  the record; `[driver].worktree` on; `git fetch origin +refs/heads/<branch>:…` succeeds
  (`pinned_head`). Then the reopen described in item 5 above. `_carry_forward_into_brief`
  (base `driver.py:369`) is never called; the round writes its own block.
- **Build base** — first rung of `worktree._target` (new `worktree.py:100-102`): a live round
  returns `pinned_head` (or a ref that resolves nowhere when the record has none, so callers
  fail closed).
- **Verifier base** — rung 0 in `gates._run_one` (new `gates.py:562-586`): fetch
  `origin/<branch>`, fail the row with "PR head moved: <pinned> -> <now>" or "PR head
  unreadable: …", else `PDCA_BASE=origin/<branch>`.
- **drift** — target base + each `contribution` archive in order + `patch.diff` (new
  `drift.py:30-59`, `:104-114`); never fetches the PR branch.
- **Reply plan** — `assemble.assemble_summary` passes this Check's §6 rows (no STANDING
  Validation row, no plan-advisory rows, no deferred-ledger rows) to
  `remark_round.record_reply_plan` (new `assemble.py:605`; section before §9 at new `:660`),
  which records `verdict` + `reply` per thread in the record.
- **T4** — `cli.contribution_problems` adds `remark_round.reply_problems` (new `cli.py:1335`);
  `_contribcheck` as in item 2.
- **Holds** — `publish.publish` refuses first (new `publish.py:163`); the flow's publish loop
  skips round bundles (new `flow.py:3482`); `_merge_one` refuses (item 3);
  `flow._merge_way_out` returns the round line (new `flow.py:1635`); `flow._terminal_hint`
  too (new `flow.py:2164`); every round bundle a run meets is held as `"round"` (new
  `flow.py:3654`, `:3944`), so the run exits non-zero.
- **Config / state / docs** — `[driver].remark_rounds` (new `config.py:403`, parsed at
  `:776-781`, warn and fall back to 0 like `merge_wait_secs`); `REMARK_ROUND` in
  `CYCLE_EVIDENCE_ONLY` (new `state.py:199`), `REMARK_RESPONSES` in `DOWNSTREAM_OF_BRIEF`
  (new `state.py:169`); `docs/07-crosscutting.md`, `template/pdca.toml.jinja`,
  `docs/09-configuration-reference.md`.

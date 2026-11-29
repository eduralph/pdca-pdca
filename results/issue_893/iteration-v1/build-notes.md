# Build notes — issue 893: the carry brings a continued line up to date with the base

Target: `eduralph/pdca-harness` @ `main`, worktree base `43b112c`. All `path:line` below are
on the patched tree unless marked "base".

## What changed

**`template/src/pdca_harness/integrate.py`**

- `fold` gets `refreshed: dict[tuple[str, str], str] | None = None` (:395), documented at
  :544-563. `None` (every caller but the carry) = today's code path.
- Dry-run plan (:620-622): when `refreshed is not None` and the start is not `fresh`, one
  more line, `git merge --no-ff --signoff <base_ref>   (into <line>, if origin has it and it
  is behind <base_ref>)`. Same conditional wording as the `auto` plan (base :566-568). The
  force wording is unchanged. Wave folds pass no `refreshed`, so they print nothing new.
- The bundle loop (base :625-702) is now the nested `passes(begin, skip, keep)` (:680-763),
  which returns a `_Passes` record (:360-379). Same code, with `skipped`/`holds`/`start_ref`
  swapped for the attempt's own `skip`/`keep`/`begin`. Per-attempt state (`dropped`,
  `failed`, `work`, `conflicting`, `took`, `ends`) lives inside it; only `read` is shared
  (#633). A #672 restart goes back to the attempt's own `begin` (:760-762), so a restart
  inside the refreshed attempt keeps the refresh.
- The refresh (:765-807): only when `refreshed is not None and skipped is not None and not
  fresh`. It comes after the continue-tip check, the checkout and `owners` (base :598-624).
  `_refresh_line` (:1694-1751) merges the base. If kept, the passes run on the refreshed
  tip (B). If B leaves nothing off, B stands and the line-as-found passes (A) never run. If B
  leaves something off, or raises a plain `IntegrationError`, the tree is reset, A runs on
  `start_ref`, and B stands only if `B.off ⊆ A.off`. Otherwise A stands and `_left_off`
  (:1760-1776) words the warning. The standing attempt's tip is checked out with
  `checkout -B` (:802-804); a failed checkout raises a plain `IntegrationError`, as base
  :701-702 does. The standing attempt's `skipped`/`holds` are copied into the caller's
  (:805-807). Then `_built_on_skipped`, the clash judgement, the all-skipped `continue` and
  the push run once, unchanged, on the standing attempt (the locals are rebound at
  :809-810, so that code is byte-identical).
- One stderr warning per dropped refresh (:808-811): `integrate: <line> is not brought up to
  date with <base_ref> — <cause and step>. This fold continues it from its tip on origin
  without <base_ref>.`
- `refreshed[(repo, base)] = <merge commit>` is written only after a successful push, and
  only when B stood (:857-858).
- `_refresh_line` (:1694-1751) mirrors `_take_in_base` (base :1537-1582):
  - `_in_line` (it raises only plain `IntegrationError`) → drop, naming the error.
  - `_merge` with a signed-off `pdca-integrate: <base_ref> (brings <line> up to date)`
    message. rc≠0 with no paths → drop: "`git merge` exited N with no conflicting path: a
    git step failed; check that checkout, then re-run" (the base :1556-1559 wording).
    rc≠0 with paths → drop: "update the PR branch that changed <path> (<bundle>) on <line>
    from <base_ref> (resolving the conflict), then re-run".
  - `_undone_paths` unchanged as the judge. A plain `IntegrationError` → `_reset_line`, then
    drop naming the error. Non-empty → `_reset_line`, then drop with `_removed`'s
    path/bundle naming and the removal step the brief gives word for word (revert the
    revert / drop the bundle and re-issue without it / deleting the line would build
    without that work). It never uses `_take_in_base`'s "is gone … Not building the next
    wave" sentence.
  - `IntegrationTreeError` (from `_merge`'s tip read) and `_LineBroken` (from `_reset_line`)
    are re-raised, so the fold stops. Leg (ix) covers this.
- `_step_failed` (:1753-1757): the error text, with "check that checkout, then re-run"
  added only when the message has no step already.
- `_last_changed` (:1779-1797): for conflict paths, the owners of the newest line commit
  that changed the path and is a bundle's own commit, "as `_undone_paths` attributes it".
  To share that logic without copying it, the attribution half of `_undone_paths` moved
  into `_owned` (:1962-1990). `_undone_paths` now ends `return _owned(...)` (:1959). Same
  statements in the same order; behaviour unchanged. A git read failure in `_last_changed`
  names no bundle (it is a hint, never a stop).
- Module docstring (:37-41) gets one sentence on the refresh.

**`template/src/pdca_harness/flow.py`**

- `_fold_lines` gets `refreshed` (:1350) and passes it to `integrate.fold` (:1390);
  docstring at :1376-1378.
- `_carry_finished`: the dry-run fold passes `refreshed={}` (:1897); the real fold passes a
  per-target `refreshed` dict (:1935, :1941). A red re-gate on a target in `refreshed`
  (:1960-1966) holds the carried ids with "the re-gate of <line> carrying it is red; this
  run merged <base_ref> into <line> before the re-gate — <base_ref> itself may be red" and
  the `line` hint (base :1454-1455). Without a kept refresh the text is today's (:1967).
  Docstring :1826-1832.
- #655 hold (:938-955): the `does not have` case now says "re-run with the same ids: before
  wave 0 the re-run brings <branch> up to date with <base> (merging … when it continues
  the line, starting from <base> when origin has none) and builds <d> once the line has the
  merge. If that run reports that refresh dropped, its warning line gives the step; or,
  once this run ends, delete <branch> on origin, then re-run". The substring `delete
  {branch} on origin, then re-run` stays. The `is not known to have` case keeps today's
  text exactly.
- #626 squash `after` sentence (:907-911), reworded as the brief gives it. The `stale` and
  `unjudged` branches and `DROP_PREREQ` are unchanged.
- `_runnable` docstring (:766-775).

**`docs/07-crosscutting.md`** — carry paragraph (:810-816), :841-846, :935-941, and a full
rewrite of the old :949-963, now :956-1016 (the line follows the base at the carry; each
drop cause and its step; a kept refresh cannot be undone; the red re-gate; "Known limits of
the refresh" lists each limit from the brief as a limit).

## Decisions, and what I ruled out

1. **Refresh merge first, then B, then A only if needed.** The brief describes A then B.
   The outcome is the same; the order is not observable except in cost and stderr:
   - If the refresh merge itself drops (conflict, removal, git failure), only A runs, on
     the caller's own dicts, with no extra work: exactly today's fold. A-first would run A
     with throw-away dicts and then copy, and would also run the passes twice.
   - If B leaves nothing off (the common case, leg (i)), A never runs, which saves one full
     set of bundle merges. The rule "B stands iff `B.off ⊆ A.off`" is trivially true when
     `B.off` is empty.
   - When A does run after B, the rule is applied as written. Legs (iv), (iv-b) and (iv-c)
     cover all three outcomes: A stands, B stands after A ran, and A stands with a held
     bundle not named.
2. **No stderr capture per attempt.** When both attempts run, a gone branch's
   `_gone_branch` / `_take_in_base` line can print twice. The brief accepts the
   double host read; the two lines are identical. I ruled out
   `contextlib.redirect_stderr` because it swaps `sys.stderr` for the whole process, and
   the driver has threads (`flow.py:595-614` lanes, `progress.py` drain threads) whose
   output would be swallowed or misattributed. Doing it properly would mean threading a
   `say=` callable through `_merge_published` → `_gone_branch` → `_take_in_base` (3
   signatures, about 6 call sites), for a cosmetic duplicate in a rare case. Not done.
3. **`conflicting` is now recorded for every `_Conflict`**, not only when `clashes is not
   None` (base :698-700 → :736-737). B's warning needs the paths. The only reader is the
   clash judgement, which is still guarded by `clashes is not None` (:819), so nothing
   changes when the flag is off.
4. **The refresh needs `skipped` too.** Only the carry turns the refresh on, and it always
   passes `skipped`. Without `skipped`, B could not record its skips. Documented as
   "``refreshed`` …, with ``skipped``".
5. **A plain `IntegrationError` inside B's passes** (a `_work`/`_hold_work` git read, a
   restart checkout) drops the refresh with one warning and runs A. This is the brief's
   default rule ("anything not listed drops the refresh … the carry behaves exactly as it
   does today on the line as found"). Extra test:
   `test_a_git_step_that_fails_on_the_refreshed_line_keeps_the_line_as_found`
   (test :391). `IntegrationTreeError` and `_LineBroken` still stop the fold.
6. **Extracting `_owned` from `_undone_paths`** instead of copying about 25 lines of
   ownership walk into a new helper. The brief says `_undone_paths` stays "unchanged"; I
   read that as unchanged behaviour (it is still the judge, with the same result). The diff
   in `_undone_paths` is the tail moved verbatim into `_owned` plus the `undone` → `paths`
   rename. If the reviewer wants zero diff there, the alternative is a duplicated walk.
7. **The warning's wording.** "integrate: <line> is not brought up to date with <base_ref>
   — …". It avoids "is behind", which a failed `_in_line` cannot confirm.

## Existing tests that moved (reconciled against the brief's list)

Full driver suite on the patched tree, before I touched any existing test: 2959 ran, 14
failures, all on the brief's list and nothing else:

- `test_flow_merged_prereq_on_line.py`: :291 `test_a_carried_prerequisite_whose_head_is_on_the_line_counts`
  and :315 `test_the_way_out_is_to_delete_the_line_then_re_run`. Updated: :293 now asserts
  `old` is an ancestor, `tip != old`, and `merge_oid["P"]` is an ancestor. :315 became
  `test_the_way_out_is_a_re_run_that_brings_the_line_up_to_date` (:319) plus
  `test_deleting_the_line_still_works` (:338). Header docstring :11-17 rewritten.
- `test_stack_squash_merge.py`, 12 cases:
  - the three `_assert_older_line_is_named` callers and :1295 → renamed
    `_assert_older_line_is_refreshed` / `test_an_older_line_is_refreshed_*` (:1272-1303),
    plain drop step, no delete, the line has `oid`;
  - :1303 → the drop alone, no delete (:1305);
  - :1318 / :1486 / :1572 → inverted and renamed `…builds_d_on_…` (:1320, :1489, :1577);
  - :1529 → the last assert flips to True (:1533);
  - :1589 → `…brings_only_that_lines_step` (:1595): the line itself is no longer named,
    only `other` "if it is there", no "Naming issue_O too";
  - :1616 → `assertNotIn(delete line)` (:1622);
  - :1778 → no delete, and "which has the merge commit" is not in the plain step (:1785).
- Every case the brief listed as "unchanged by this reading" passed without edits (:1333,
  :1353, :1383, :1424, :1443-1466, :1467, :1501, :1510, :1521, :1677, :1689, :1705, :1751,
  :1787), as did all of `test_flow_resume_stack_prereqs.py`,
  `test_flow_reissue_after_conflict_hold.py`, `test_flow_cross_wave_fold_holds.py` and
  `test_flow_dependency_scoped_bases.py`. The brief's list matched the run exactly.

## The new test: `template/tests/test_flow_continued_line_refresh.py` (14 cases)

It imports only modules (`flow, integrate, publish, state`); `StackFoldGit` is loaded by
path; `gh` is stubbed in front of `subprocess.run`, which also records every `git push`. It
drives `flow._drive_and_act`. Legs: (i) :221, (ii) :256, (iii) :299, (iv) :321, (iv-b)
:340, (iv-c) :359, default rule :391, (v) :417, (vi) :442, (vii) :456, (viii) :474 and
:488, (ix) :502, (x) :515.

Runs, all through the project's own runners:

- Baseline driver suite on the untouched base: 2946 ran, OK (skipped=2).
- `engine/scripts/run-verify.sh` (C4, `PDCA_BUNDLE` set to this bundle): **C4 PASS**.
  - Green leg: 14 / 10 / 117 tests OK.
  - Red leg (production hunks reverted): new file FAILED (failures=11 of 14);
    `test_flow_merged_prereq_on_line` failures=2; `test_stack_squash_merge` failures=12.
    All are assertion failures; no module failed to import.
  - The three new cases green on the red leg are the ones the brief pins as unchanged:
    (vi) `test_a_line_that_has_the_base_gets_no_new_commit`, (x)
    `test_a_re_run_with_no_carry_starts_the_line_fresh_with_no_refresh`, and
    `test_a_line_not_known_to_lack_the_merge_keeps_the_delete_step_alone` (the "is not
    known to have" text is kept by design).
- `engine/scripts/run-docs-check.sh` (T2): docs lint clean, site render + link audit clean.
- `engine/scripts/run-suite.sh` (T3) before the default-rule edit: root suite 52 OK,
  driver suite 2960 OK (skipped=2). Re-run on the final patch: root suite 52 OK, driver
  suite 2961 OK (skipped=2).

### Refute-your-own-test (forced answers)

- **(a) Genuine red? Yes.** I reverted the production hunks
  (`git diff -- template/src | git apply -R`) and re-ran. 10 of the 13 cases at that time
  failed. Each failed for the reason the brief's Falsifiability predicts:
  - (i): `issue_D` not in `seen`, D held again.
  - (ii), (iii), (iv), (iv-c): `0 != 1` warnings.
  - (iv-b): `main` not an ancestor of D's tip.
  - (v): "this run merged origin/main …" missing from W's hold.
  - (vii): the plan line is missing.
  - (viii): "re-run with the same ids" missing.
  - (ix): `broken.called` is False, so the `_reset_line` mock was never hit.

  The C4 script then reproduced this with the final patch: 11 of 14, including the
  default-rule case, which fails pre-fix because no warning is printed.
- **(b) Production path? Yes.** Every case runs `flow._drive_and_act` → `_carry_finished` →
  `_fold_lines` → the real `integrate.fold` → `_refresh_line`, real git against a bare
  origin. The `integrate.fold` wrapper in `_run` calls the real fold and only runs a hook
  afterwards. The only stand-ins are the leaves (`_drive_wave`, `_publish_bundle`,
  `draft_texts`) and `gh`, the same ones the peer test `test_flow_merged_prereq_on_line.py`
  uses. Two cases inject a failure into a production helper: `_reset_line` raising
  `_LineBroken` (ix), and `_work` raising once (default rule). Both are the fault being
  tested, not a replacement for the code under test.
- **(c) Fixture includes the fault? Yes.** The line on origin really is behind `main`; it is
  never deleted or curated:
  - (i) and (v): P's PR really merged into `main` after the line was cut.
  - (ii): `base.txt` really conflicts.
  - (iii): `main` really merged and reverted W, so `main:w.txt` is absent (asserted).
  - (iv) and (iv-c): W's fixup really conflicts with `main`, and V's branch really holds
    W's fixup and really was updated from `main` with the conflict resolved.
  - (iv-b): X really conflicts with W.

## Commit-readiness

The target configures no formatter and no commit hooks: no `.pre-commit-config.yaml`, no
`core.hooksPath`, no installed hooks, and no linter in CI or `pyproject`. Its commit rules
are DCO sign-off and a conventional subject (AGENTS.md), which belong to publish.

- `git diff --check`: clean.
- No added line is over 100 characters; the three long lines in `flow.py` were already
  there on the base.
- `docs/07-crosscutting.md` is not an immutable design doc (only `docs/design/adr` and
  proposals are).

## Not done / limits

- Per the brief I did not pin the known-limit over-refusal cases (a base reverting its own
  post-cut change; a base editing a bundle's line). Child-2 changes them.
- No external dependency was needed beyond what the brief lists (none): git and python3
  only.

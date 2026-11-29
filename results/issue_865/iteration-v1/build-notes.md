# Build notes — issue 865 / merged-into-checks-patch-digest

Base: the worktree at `$PDCA_WORKTREE`, HEAD `99cab81` (`pdca-integration/main-r779a4b382b38`:
`origin/main` 43b112c + the folded 671 and 782). The brief's line numbers are on 43b112c. Below,
"was" cites the base and "now" cites the patched file. The patch also applies to bare 43b112c
(`git apply --cached --check` against a scratch index of 43b112c: every hunk applies, `flow.py`
at an offset of up to −465 lines, `publish.py` +2).

## What changed, and why

**One release rule, one comparison.** The brief asks the release check to agree with
`merged.marked_for_this_patch` (was `merged.py:250-257`) rather than add a second definition. So
the comparison "is this digest the patch's sha256 now, and never when the patch cannot be read"
moved into `merged._is_this_patch` (now `merged.py:295-300`). `marked_for_this_patch` (now
`:272-278`) and the new `merged.for_this_patch` (now `:281-292`) both call it.
`for_this_patch` returns three values. `True`: every digest on the record (`patch_digest` and
`merge_eligible_patch`, whichever are present) equals the hash now. `False`: one doesn't (another
patch's, a non-string, or an unreadable patch). `None`: no digest key at all, i.e. a legacy record.

**`merged_into`** (now `merged.py:88-150`): after the existing `counts_into` refusal (was
`:121-126`), a record with `for_this_patch(...) is False` returns `False`. It prints a `merged:`
line modelled on that refusal (now `:141-148`), saying either "published for a different
patch.diff … (an older attempt)" or "its patch.diff cannot be read". The check runs whether or not
there is a target, so a #186 dependent with no target is covered too (brief Cases). A `None`
(legacy) record is counted as before.

**Publish writes the digest** (leg f): `publish.py:393` computes `merged.patch_hash(d)` just
before the steps that `git apply` the same file. `:443` stores it as `merged.PATCH_DIGEST`
(`"patch_digest"`, `merged.py:55`) in the new-PR / stacked-PR record (was `publish.py:435-440`).
The `Onto branch` writer (`publish.py:~563`) is untouched, as (f) says. The digest is written even
if it is `None` (only if `read_bytes` failed while `git apply` of the same file succeeded). A
null digest makes `for_this_patch` return `False`, so it fails closed instead of looking like a
legacy record.

**Hold lines (flow.py):**
- `_runnable` stack mode: after the squash check, a prerequisite whose record counts for D's base
  but whose digest is rejected goes into a new `older` list (now `flow.py:1308-1315`), never into
  `unmerged` or `carryable`. That keeps it off the `elif unmerged:` line (was `:1312-1318`), which
  says to name it in the command or wait. Its own hold line is at now `:1337-1341`, using the same
  skeleton as merge mode ("prerequisite(s) X not merged into main (org/repo); not built on a base
  missing them. X: …"). The runnable condition now includes `not older` (now `:1424-1427`).
- Merge mode: such a prerequisite stays in `unmerged`, and `_merge_way_out` gives the step. It
  calls `_older_attempt` right after its `counts_into` check (now `:2155-2157`), before the
  CLOSED "reopen it" branch and the "not marked → merge by hand" branch, so (d) and the closed
  case get re-publish advice. The superseded text "or merge this PR by hand as it stands" (was
  `:2070-2074`) is gone. That `marked_for_this_patch` branch can now only be reached by a marker
  with no hash, so its text says that (now `:2172-2174`).
- `_older_attempt` (now `:1462-1500`) is the one text builder for both modes; `then` is the
  mode's last step. It reads the PR state once, only for a record already known to be another
  patch's, and words the step by state:
  - MERGED: re-publish so the accepted patch lands on main as well. It never says the old content
    goes away (g2).
  - OPEN: close it, then re-publish.
  - CLOSED: re-publish, not reopen.
  - unreadable state: close it if it is open.
  - A patch that cannot be read (`has_patch` None or no hash): restore the file, or re-publish.
    No `gh` read.
- `_merge_prereqs` (a prerequisite's own prerequisite) uses the same `_released` (now `:2292`), so
  an older attempt below a marked PR stops the walk merging it, and the note names it through
  `_merge_way_out`.
- `_uncounted_squash` docstring (was `:1415-1418`, now `:1509-1514`) now says a counting record
  can also be a merged PR refused for its digest, and that `""` there is what keeps it off the
  "drop the edge" path.

**The no-digest note (e).** `_note_no_digest` (now `flow.py:1440-1459`) prints
`flow: note — issue_P's publish record carries no patch digest (it predates #865) …`. It runs
only after `merged_into` says yes (`_released`, now `:1431-1437`), and never for a close/no-fix
prerequisite. `_drive_and_act` creates one `noted` set per run (now `:3867`) and passes it to
`_merge_prereqs` (`:3869`) and every wave's `_runnable` (`:3910`), so the note prints once per
prerequisite per run. Direct `_runnable` calls (`noted=None`) print it every time.

**Docs (i):** `docs/07-crosscutting.md`.
- Stack mode: new text at now `:977-989`, after "wait for the merge and re-run" (was `:977`).
- Merge mode: the older-attempt bullet (was `:1045-1048`, now `:1058-1060`) loses "as it stands".
- The release rule (was `:1057-1061`, now `:1070-1084`; the added text is `:1074-1084`) gains
  the patch condition, the "stays on the base" sentence and the no-digest rule.
- `lint_docs.py`: OK.

## Tests the patch changes (pinned the opposite)

- `_old_head_held`: now asserts "older attempt" and the re-publish step, and that "as it stands"
  and "merge the PR by hand" are absent.
- `test_merging_a_pr_for_another_patch_by_hand_releases_the_dependent` is renamed
  `…_does_not_release_the_dependent` and reversed: after the hand merge, D is held
  (`_older_merge_held`). This is the brief's (a) for the marked shape.
- **Not in the brief's Supersedes list, but pinned the opposite:**
  `test_a_prereq_whose_patch_cannot_be_read_holds_only_its_dependent`. Its fixture is a *marked*
  P whose `patch.diff` is overwritten with non-text bytes, so the mark's hash no longer matches.
  Its second half ("Following it works: the PR's merge says what the file cannot") asserted that a
  hand merge releases D. Under the brief's fail-closed rule and (h), a record with a digest and a
  patch that can't be read is never released, so D is now held after that merge. I rewrote the
  test: the line says the patch cannot be read and to restore it; a hand merge doesn't release D;
  restoring the original bytes (kept by `_bad_patch` in `self.unbroken`) and re-running does.
  **The human should confirm this reversal at sign-off.** It follows from the brief's rule, but
  the brief did not list it.

## New tests

Merge mode, real git (`MergeResume`, after `test_a_marker_is_not_trusted_for_a_patch_it_cannot_read`):
- (a) unmarked + `patch_digest`, plain and `Depends on (merged)`
- (c) matching digest, unmarked and marked
- (d) open unmarked older attempt
- closed older attempt (re-publish, not reopen)
- (e) one note for two dependents in a run, and again in the next run; no note when the record
  releases nothing
- (f) the real publish writes the digest, and a second publish writes the new one
- (g) close, re-publish, hand merge: D has `P2.txt`, not `P.txt`
- (g2) merged older attempt, re-publish, hand merge: D has `P2.txt`. Per the brief, the test does
  not assert `P.txt` is absent.
- (h) digest on record and `patch.diff` unreadable. Fault injection: `Path.read_bytes` and
  `Path.read_text` raise `EACCES` for that one file and pass every other path through. Once the
  file is readable again, D is released.
- an older attempt under a marked prerequisite stops the walk (`_merge_prereqs`)

Stack mode, offline (`OutOfBatchPrereqHold`):
- (b) MERGED: `patch_digest` via `flow_ids`; `merge_eligible_patch` via the sweep;
  `Depends on (merged)`
- (b2) OPEN, CLOSED, and state unreadable (`gh` failing)
- (c) MERGED with a matching digest → built; OPEN with a matching digest keeps the old carry advice
- (e) one note for two dependents
- #186 no-target dependent with an older attempt → not ready, `merged:` line names it
- a dry run asks no host about an older attempt

The squash Case is covered by `_older_held` asserting no "drop issue_P" on a MERGED counting
record. `_uncounted_squash` returns `""` before any git for a counting record (`flow.py:1515-1517`).

## Alternatives ruled out (with cost)

- **Note printed inside `merged_into` with a `noted=` keyword.** `test_flow_slice.py:1991` asserts
  `m.assert_called_once_with(self.cfg, "X", "org/repo", "main")` on a mocked `merged_into`.
  Always passing `noted=` breaks it. The fix would be a one-line edit there, but it would add
  `test_flow_slice.py` (2000+ lines, also touched by the 671/782 integrations on this line) to the
  patch and so to C4's TESTS list, which raises conflict risk with no gain. Keeping
  `merged_into`'s signature and noting in flow (`_released` + `_note_no_digest`, ~30 lines) costs
  one extra record read after a yes.
- **A module-level memo in `merged.py`, reset per run.** Rejected: hidden global state that
  direct `_runnable` calls in tests would share across test cases.
- **Digest check before the `gh` read in `merged_into`.** It saves one read for an older attempt,
  but `test_a_pr_for_another_patch_costs_the_walk_no_gh_read` pins 2 reads. The `merged:` line
  also could not say "merged", and an OPEN older attempt for a #186 no-target dependent would
  print a new line. Kept after the state read.
- **Merge mode routed through the new `older` list.** It would bypass `_merge_way_out`, which
  `_merge_prereqs`' notes also use (brief Case: "via `_merge_way_out`"). So merge mode keeps
  `unmerged` and the way out supplies the text.
- **Make the walk's `takes()` also require `patch_digest` to match.** Out of scope (brief: the
  walk's rule is "already correct"). The gap: a marker hash that matches while `patch_digest`
  differs. No normal path writes that, since a wave marks only a PR its own publish pushed this
  run, when both are computed from the same file. If it happened, the walk would merge the PR and
  `merged_into` would then refuse it, holding D with the older-attempt line. That fails closed,
  but a PR gets merged.

## Not done / out of scope (as the brief scopes it)

- The stack-mode pre-wave carry of a finished id rebuilt and never re-published
  (`_carry_finished`): unchanged.
- `merged.is_merged` and its callers (`merge.py:814`, the `cli.py` status column): unchanged.
- No back-fill of digests into existing records.

## Sign-off decision carried from Plan (not an external dependency)

**(e) the no-digest rule.** As the brief asks, the patch trusts a record with no digest and
prints one note. The consequence is the brief's own repro for the *unmarked* shape: `_opened("P")`
(the fixture record has no digest), `_rebuilt_patch`, `_merged_by_hand`, `_run(["D"])`. **It still
reaches COMPLETE with `P.txt` after this patch, only with the note.** Every `publish.json` on disk
today is in that state until it is re-published. Only records written by the new publish (or
marked by #839) are protected. Reversing the rule means a one-line change in `merged_into`
(treat `for_this_patch(...) is None` like `False` when the patch is non-empty) and flipping the
two (e) tests plus every existing test that hand-merges a fixture PR.

## Refuting my own test (forced)

- **(a) Genuine red?** Yes. `engine/scripts/run-verify.sh` (the C4 gate, run with
  `PDCA_BUNDLE`/`PDCA_WORKTREE` set) reverted the production hunks (`flow.py`, `merged.py`,
  `publish.py`), kept the tests, and got `FAILED (failures=8)` (stack module, 42 tests) and
  `FAILED (failures=19)` (merge module, 141 tests); green leg `OK` / `OK`; verdict
  `PDCA-EVIDENCE: C4 PASS`. The 27 red tests include every leg the brief expects red: (a) ×3,
  (b) ×3, (b2) ×3, (d), merge-mode closed, (e) ×2, (f), (g), (g2), (h) ×2, `_merge_prereqs`,
  #186 no-target, plus the updated `_old_head_held` callers. Green on both legs, as intended
  guards: (c) ×4, the dry run, no note when nothing is released. No module failed to import (the
  tests import only modules and spell `"patch_digest"` as a string literal).
- **(b) Production path?** Yes. The merge-mode legs run `flow.flow_ids` through the real
  `_merge_prereqs`, `_runnable`, `merged.merged_into`, `_merge_way_out` and `worktree.ensure` on
  real git (`StackFoldGit`). (f), (g) and (g2) run the real `publish.publish` writer. Only `gh`
  and the build/publish leaves are stubbed, as the suite already did. The stack legs run
  `flow.flow_ids`/`flow_batch` through the real `_runnable` and `merged_into`, with `gh pr view`
  stubbed. Nothing re-implements the rule. The (h) fault injection makes only the file read fail
  and leaves `has_patch`/`patch_hash` to run.
- **(c) Fixture includes the fault?** Yes. Each refusal test's record carries a digest that does
  not match the `patch.diff` the bundle holds (a real rebuild via `_rebuilt_patch`, or an
  explicit other hash), and the PR is really merged on `origin` (`_merged_by_hand` →
  `git merge --no-ff`) for the merged shapes. (g)/(g2) check what D's worktree actually holds
  (`P2.txt`).

## Other checks

- Full offline driver suite (`cd template && PYTHONPATH=src python3 -m unittest discover -s
  tests`, the INTEGRATION §3 command): `Ran 3025 tests … OK (skipped=2)`.
- `python3 docs/publishing/tools/lint_docs.py`: `lint_docs: OK`.
- The target has no pre-commit config or formatter. Added lines are ≤ 100 columns, matching the
  files' style.
- **Conflicts with 861:** both edit `_runnable`'s hold lines and `docs/07-crosscutting.md`; expect
  a rebase. Open PR #906 edits `test_merge_resume_stranded_prereq.py` and `docs/07`, so expect one
  there too.

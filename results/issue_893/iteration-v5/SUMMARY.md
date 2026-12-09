# Result — issue 893 / stack-refresh-continued-line-onto-current-base

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: On the `StackFoldGit` real-git fixture with `gh` stubbed, driving `flow._drive_and_act` as `template/tests/test_flow_merged_prereq_on_line.py` does. **(i) Main case:** an earlier run of batch `[W, D]` left `pdca-integration/main-r<key>` on origin with W's head on it; P's PR then merged into `main` with a merge commit (`_merge`, test :92); the re-run drives D (`Depends on: W`, `Depends on (merged): P`, `Stacks on: W`) with the line still on origin, nothing deleted → stderr has `carried issue_W`; D is built (COMPLETE) on a line tip `t` such that `origin/main`'s tip is an ancestor of `t`, the line's previous tip `old` is an ancestor of `t`, `t != old`, and the fold pushed without force (`old` still reachable from `origin/<line>`); no line of stderr holds D for P ("does not have that merge" is absent). **(ii) Textual conflict:** `main` edits a file so the base does not merge onto the line (a real conflict) → ONE stderr warning names the line, `origin/main`, the conflicting path(s) and the step (update the PR branch that changed those paths on the line from `origin/main`, then re-run); the line's tip on origin after the run has `old` as an ancestor and NOT `origin/main`'s tip (unless a carried branch itself brings it in); a dependent that builds today still builds (E with `Depends on: P` whose head is on the line, as `test_a_carried_prerequisite_whose_head_is_on_the_line_counts` :291-311 builds it); a dependent the #655 check holds is held with the #655 message. **(iii) Would remove work:** W is on the line; `main` merged W's PR with a merge commit and then reverted it (the fixture's `_revert_on_main`, `test_integrate_stack_bases.py:463`) → the refresh is dropped with ONE warning naming the path and W (the path/bundle naming of `_removed`, `integrate.py:1584-1595` — NOT the `_take_in_base` sentence at :1572-1578, which says the run is not building and W's branch is gone, both false here) and the step for a removal (below); W's file is still on the tip the run builds on; the carry's result is today's. **(iv) A carried branch the refresh would leave off:** W merges onto the line as found but conflicts with the refreshed line (main changed a file W changed, incompatibly) → the refresh is dropped, ONE warning names W, `origin/main`, the path and the step (update W's PR branch from `origin/main`, resolving the conflict, then re-run); W is carried and D built exactly as today (same tip the carry would push today). **(iv-b) A skip the refresh did not cause:** `clean = [W, X]`, X's branch conflicts with the line as found AND with the refreshed line, W merges on both → the refresh is KEPT (D built on a tip with `origin/main`), X is held with its own reason (the #694 clash text), and NO refresh warning is printed. **(iv-c) A #672 hold inside the refreshed attempt:** `clean = [W, V]`, V's branch was cut from W's and holds W's work; W conflicts only with the refreshed line → the refreshed attempt skips W and takes V back off (#672); the found-line attempt takes both → the refresh is dropped, W and V are carried, D is built on today's tip, ONE warning names W (the bundle left off) and not V; the caller's `skipped`/`holds` hold nothing from the abandoned attempt (no "built on W" hold is printed for V). **(v) Red re-gate after a kept refresh:** with `regate_between_waves` and `gates.run_integration` stubbed red → the carried ids are held with a text that still contains `re-gate` and `{line}`, now says this run merged `origin/main` into the line before the re-gate, and gives the `line` hint's step (`delete {line} on origin … then re-issue`, `flow.py:1454-1455`) instead of `open`'s; the line on origin is at the pushed tip (no other fold of that target runs in this test). **(vi) Line already current:** `origin/main`'s tip is already an ancestor of the line → no new commit; tip unchanged; no warning. **(vii) Dry-run** (stub publisher, `flow.py:1871-1874`): the carry's printed plan has a line naming the merge of `origin/main` into the line, worded as conditional like the `auto` plan at `integrate.py:566-568` ("if origin has it and it is behind"); nothing is pushed; a wave fold's dry-run plan (`_fold_lines(dry=True)`, `flow.py:3504-3507`, driven as `test_flow_resume_stack_prereqs.py:331` drives a dry run) has NO such line. **(viii) Hold text:** the #655 hold line (`flow.py:931-942`) still contains the substring `delete {branch} on origin, then re-run` (the shared `_held` helper, test :184-199, and its callers :232, :240, :269, :277 pass unchanged), and in the `does not have` case now says that a re-run with the same ids brings `{branch}` up to date with `{base}` before wave 0 and builds `{d.name}` when the line then has the merge, and that the delete step is for when the run reports that refresh dropped (that warning line gives the step for its cause); the `is not known to have` case (`flow.py:933-934`, tests :269/:277) keeps today's wording. **(ix) A drop that cannot be made:** `integrate._reset_line` mocked to raise `integrate._LineBroken` while the refresh is being dropped → the fold stops (nothing pushed, origin's tip unchanged), every clean id is held through `flow.py:1917-1921` as a failed fold holds them today, and the run goes on. **(x) A re-run with no carry:** D with only `Depends on (merged): P` (no plain `Depends on` to a finished id), held in run 1 on a line cut before P's merge → the re-run has no carry, so the target's first fold starts fresh from `origin/main` (force-pushed, as today) and D builds: no refresh, no warning. **Existing tests that change (update them in this patch; the C4 gate runs every changed `template/tests/*.py` in both legs, and T3 runs the whole suite):** `test_flow_merged_prereq_on_line.py` :315-330 — the middle re-run (line still on origin) now builds D on a tip with `merge_oid["P"]`, `fix/W` and `old` as ancestors; the delete step is no longer needed (rename, or keep as "deleting the line still works"); :291-311 — `assertEqual(tip, old)` (:308) and `assertFalse(_ancestor(merge_oid["P"], tip))` (:310) become: `old` is an ancestor of `tip`, `tip != old`, `merge_oid["P"]` IS an ancestor; D and E still build; its header docstring :11-14 ("the line does not follow the base … so the line is deleted on origin first") is rewritten. `test_stack_squash_merge.py` — every case whose re-run continues an origin line after P's squash moved `main` now finds the merge commit on the refreshed line, so `stale` (`flow.py:907-914`) is empty and the hold gives the plain drop step with no `delete {line}`: `_assert_older_line_is_named` (:1272-1284) and its three callers (:1286-1293), :1295, :1303 (the first hold no longer asks for the delete; the drop alone builds on the merge), :1318 and :1486 and :1572 (pinned negatives — D is now built on a tip that HAS `oid`; invert them, they pin the docs' new sentence), :1529 (the last assert, `# hence the step`, flips to True), :1589 (only the other line's "if it is there" step remains; the `Naming issue_O too … as well` sentence from `stale and carryable` goes), :1616 (E's hold no longer asks to delete `line`), :1778 (no delete, and the "which has the merge commit" phrase is not in the plain step). Unchanged by this reading, and worth confirming by running the suite: :1333, :1353, :1383, :1424, :1443-1466, :1467, :1501, :1510 (asserts only `re-gate` and the not-checked step), :1521, :1677, :1689, :1705, :1751, :1787; every case in `test_flow_resume_stack_prereqs.py`, `test_flow_reissue_after_conflict_hold.py`, `test_flow_cross_wave_fold_holds.py` and `test_flow_dependency_scoped_bases.py` (there `main` moves only before a fresh line or inside a run, never before a continued carry). This list comes from reading, not from a run: reconcile it against `cd template && PYTHONPATH=src python3 -m unittest discover tests` on the patched tree and say in build-notes which cases moved.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — 1 added driver-suite test(s) import the production package 'pdca_harness'

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 shape: docs lint + site render link audit: pass — docs lint clean, site render + link audit clean
- T2 host CI parity: target docs-check.yml on the pushed tree: pass — host CI parity on the patched tree — docs lint clean, site render + link audit clean
- T3 runtime: render/update-compat + offline driver suites: pass — root suite OK, driver suite OK
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review the carry-time refresh of continued stack integration lines so dependents can build on newly merged prerequisites while preserving carried work and actionable failure diagnostics.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief supplies falsifiable ancestry, preservation, fallback and failure criteria, with explicit limits and the three round-4 corrections; these agree with the intended workflow documented at docs/07-crosscutting.md:956. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing the three production files produced 45 assertion failures across 161 tests; the principal failure leaves D held for P's missing merge, rather than failing to import (review-red.log:475; template/tests/test_flow_continued_line_refresh.py:272). |
| C3 Change | PASS | The requested checkout-diagnostic, refused-push and base-owned-file cases have executable regression coverage and matching recovery semantics; no additional scope decision is required (template/tests/test_flow_continued_line_refresh.py:921, :550, :372). |
| C4 Verification (red→green) | PASS | The same 161 tests pass with the fix; after stash restoration the full 2,981-test driver suite passes, independently confirming the frozen red→green evidence (review-green.log; review-red.log:705; review-suite.log:1975; gate-logs/C4-verify.log:895). |
| C5 Causal adequacy | PASS | The missing base ancestry is corrected before dependent builds, while conflicts, removals and refresh-only skips preserve the found-line outcome; real-Git assertions establish causality, and no capability-probe symptom guard was added (template/tests/test_flow_continued_line_refresh.py:272, :307, :351, :478). |
| T1 Structure | PASS | The carry's opt-in stays within the existing lock and push boundary; attempt results and thread-local diagnostics preserve caller isolation and failure visibility (template/src/pdca_harness/integrate.py:734, :875, :909; template/src/pdca_harness/merged.py:146). |
| T2 Shape | PASS | Independent documentation lint, 70-page render/link audit, six checker tests, 629 relative-link checks and 14 ADR checks pass; git diff --check is clean (docs/07-crosscutting.md:975; gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:10). |
| T3 Runtime | PASS | Independent driver and real-Copier render suites pass; prior-release update coverage unavailable in this one-commit snapshot is supported by five passing update cases in the frozen gate log (review-suite.log:1975; review-root-copier.log:5; gate-logs/T3-suite.log:69). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check; the substantive contribution audit must rerun at publish, as the deferred row explicitly records (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art for all seven affected paths through the current base — the supplied historical check covers three paths, while this snapshot's single commit and absent remotes cannot establish the remaining history (brief.md:14). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept carry-time refresh with persistent base merges and the documented preservation-check and red-base limits — these operational tradeoffs affect recovery and remain the maintainer's fitness decision (docs/07-crosscutting.md:973, :1017). |

Source citations resolve under `$PDCA_TARGET`; brief and evidence-log citations resolve in the review sandbox. Abbreviated line citations in a cell refer to its preceding full path.

Independent evidence:

- Ran `PYTHONPATH=src python3 -m unittest tests.test_flow_continued_line_refresh tests.test_flow_merged_prereq_on_line tests.test_stack_squash_merge` from `target/template`: 161 tests passed. Stashed only `flow.py`, `integrate.py` and `merged.py`, retained the patched tests, and reran the same command: 161 tests executed, 45 assertion failures, no import errors. The principal failure explicitly reports D held because its line lacks P's merge. Restored the stash successfully, then ran the full driver suite: 2,981 tests passed, two skipped. Logs: `review-green.log`, `review-red.log`, `review-suite.log`.
- Ran the root suite with the actual Copier installation's Python: 47 tests passed, with the prior-release update class skipped because this snapshot has no release history. The initial system-Python attempt returned 77 because Copier was not importable there; it was not treated as a pass. The frozen `gate-logs/T3-suite.log:69` records all five prior-release update tests passing and `:83` records 52 root tests passing. Local logs: `review-root.log`, `review-root-copier.log`.
- Independently ran the target documentation linter, site renderer with `--check`, documentation checker tests, relative-link checker and ADR index checker. All passed. Read every configured gate's frozen evidence, including the production-import scanner and deferred contribution audit; instance-scoped wrappers were not sought in other checkouts.
- Checked all seven patched files against the post-image blob hashes in `patch.diff`: every file matched after restoration. Target source was readable and current for this patch. No target-state caveat or confirmed implementation defect was found.
- Investigated prior art with affected-path `git log --all --oneline` and `git remote -v` in the target: only `c2495f2 pre-fix base 43b112cf995db94c63ac91cc8769520a004312b2` exists, and no remote is configured. The brief records the earlier merged/open/closed-rejected check and rejected parent rounds, but does not establish current coverage for all seven paths. This is the T5 decision above, not a code defect.

The brief declares no external dependencies. Its required real-Git conflict, rollback and ancestry scenarios ran; its expressly stubbed host interaction is the specified test boundary. The documented known limits remain sign-off considerations rather than newly discovered defects. This report is advisory and does not gate acceptance.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_893 (round 5: the three round-4 fixes)

The round-4 sign-off kept the design and asked for three fixes. I tried to break each one and to break the evidence. Two fixes hold. The third (the new removal wording) gives false advice in one case I could reproduce.

## Evidence: re-run, holds

- `template/tests/test_flow_continued_line_refresh.py` passes on the patched tree: 34/34 locally. T3 (`gate-logs/T3-suite.log:2061-2063`) shows 2981 tests passing. In the C4 red leg (`gate-logs/C4-verify.log:177-895`), 31/34 of the new tests fail. The 3 that pass are the brief's expected greens: (vi), (x) and the `is not known to have` text.
- C4 reverts the whole production change, so it cannot show that each round-4 test guards its own fix. I checked that directly by undoing one fix at a time in scratch copies:
  - Moving `kept.said = []` back above the checkout (`template/src/pdca_harness/integrate.py:908-911`) makes `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard` fail.
  - Printing the warning before the push (`integrate.py:986-1001`) makes `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops` fail.
  - Removing the `not whose and not unread` branch (`integrate.py:1879`) makes `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` fail.

  Each test goes red for its own fix, and the tests drive `flow._drive_and_act` against real git, not a copy.

## Fix 1 (keep the buffer until the checkout succeeds): could not refute

- `integrate.py:908-922`. Every exit before `kept.said = []` still has the earlier lines in `kept.said`: a failed `_reset_tree`, a failed tip read (`:903-907`) and a failed checkout (`:909-910`). The second checkout back to `on_tip` (`:918-922`) sets `kept.said = on_said` before it can raise. `kept.stopped` is pushed on the per-target `scope` (`:880`), not on the caller's `locks` stack (`:737`), so it runs as soon as that target's fold raises.

## Fix 2 (warn only after the push): could not refute

- `integrate.py:986-1001`. `kept.lines()` runs before the push (`:926`) and the warning runs after it. A refused push raises at `:993`, and `stopped` then prints the "stops on an error and pushes nothing" warning. I found no path where a push succeeds and the warning is skipped. I also found none where the warning says "continues" and nothing was pushed: the `idle` case prints "pushes nothing" at `:979`. Raises from `_built_on_skipped` or the clash judgement also reach `stopped`.

## Fix 3 (removal wording when no bundle is named): refuted for one reachable case

- NEEDS-HUMAN [human] — `template/src/pdca_harness/integrate.py:1879-1885` (and `docs/07-crosscutting.md:996-1000`): the warning says "deleting {line} on origin loses no bundle's work" when the removed file is an out-of-batch prerequisite's work, and following that advice silently builds the next dependent without that work.

  **Repro** (`work/probe/probe_prereq_revert.py`, built on the patch's own fixture):
  1. Batch `[W, D, E]`. D has `Depends on (merged): P`; P is out of the batch.
  2. P merges into main with a merge commit after the line was cut. The re-run keeps the refresh, so `p.txt` reaches the line and D is built.
  3. Main reverts P's merge. The next re-run (E, same edges) drops the refresh with: "merging it would remove p.txt …: it came onto the line from origin/main, not from a bundle … deleting … on origin loses no bundle's work and is the way out".
  4. Following that advice (delete the line, re-run with F, same edges), F is built COMPLETE on a tip without `p.txt`. No hold fires, because main still has P's merge commit, which is all the #655 check looks for.

  **Cause.** `whose` is empty only because `owners` is the batch (`integrate.py:772-775`) and P is not in it. P's commit `p1` sits on the merge's second parent, so it is not in `skip`, but no owner claims it.

  **Before fix 3.** The round-4 wording, which I confirmed by running the same probe with that branch removed, gave the safe advice here: "a revert on origin/main? … drop the bundle whose work it is … deleting … would build on origin/main without that work".

  **Test gap.** The new test (`test_flow_continued_line_refresh.py:382,391`) pushes `tmp.txt` straight onto main's first-parent chain, so it cannot tell "the base's own change" apart from "a merged PR's work that came in through the base".

  **Why [human].** The human dictated this wording and condition in the round-4 carry-forward. Fixing it means choosing between:
  - counting the batch's `Depends on (merged)` targets as owners for naming;
  - narrowing the sentence to "no carried bundle's work" and warning that a reverted merged PR's work goes too;
  - accepting it under the documented "reverted prerequisite" limit (`docs/07-crosscutting.md:1017`), whose current text covers a different case (a prerequisite never on the line).

## Other attacks: could not refute

- Owners with no publish record are skipped without being added to `unread` (`integrate.py:2123-2124`). That could have made the new wording fire wrongly. But the fold refuses a bundle with no publish ref (`unpublished`, `:263-273`), so such a bundle cannot have put work on the line.
- I tried a bundle branch rewritten after the carry, and a squash-merged bundle that a later refresh duplicated. Neither leaves `whose` empty while the work is a carried bundle's: the merge-base does not move, or the bundle's own commit is still reached through the fold's merge.
- With the refresh off, the code path is unchanged. The one difference is that `conflicting` is now filled even when `clashes` is None (`:835`), and it is still read only under `clashes is not None` (`:940`). There are no extra git reads when `kept is None` (`:961-976`).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #893 (round 5)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency.
Advisory only; nothing here gates.

## The three round-4 fixes: checked, no defect found

- `template/src/pdca_harness/integrate.py:909-911` — `kept.said = []` now runs only after the found-line `checkout -B <line> <start_ref>` succeeds. If that checkout fails, the `IntegrationError` leaves `kept.said` holding the refreshed attempt's lines, and `_Kept.stopped` (`integrate.py:449-455`, pushed on `scope` at :880) prints them. `test_a_fold_that_stops_leaving_the_refreshed_line_says_what_it_heard` covers this: it injects the checkout failure and asserts the host-failure line prints exactly once.
- `template/src/pdca_harness/integrate.py:996-1001` — the "refresh dropped" warning now prints only after a successful push. A refused push (:987-995) raises before it, so `stopped` prints the warning with "stops on an error and pushes nothing". `kept.lines()` already ran at :926, so `heard` stops the lines from printing twice. The idle path (:977-980) warns before its `continue` and never reaches the push, which is correct. `test_a_refused_push_after_a_dropped_refresh_says_the_fold_stops` pins this on the (ii) conflict fixture, and also checks that origin's tip stays at `old`.
- `template/src/pdca_harness/integrate.py:1879-1885` — when `whose` is empty and every owner's commits were read (`unread` is empty), the warning says the path came from `origin/main` and that deleting the line loses no bundle's work. When an owner could not be read, the warning keeps the revert steps. The docs paragraph (`docs/07-crosscutting.md`, "Known limits of the refresh") now covers delete/rename/revert and says every later refresh is dropped until #894 moves the cut point. Both branches are tested: `test_a_file_the_base_added_then_deleted_is_said_to_come_from_the_base` and `test_a_path_whose_bundle_the_host_cannot_name_keeps_the_revert_steps`.

## Correctness lens

I found no new correctness bug in this round's diff. Things I traced and found sound:

- The `_Passes` split (`integrate.py:779-862`) keeps the old loop's behaviour for non-refresh callers. `passes(start_ref, skipped, holds)` writes straight into the caller's dicts, as the old inline loop did.
- `conflicting` is now recorded even when `clashes is None` (:835-836). It is only read under `clashes is not None` (:939-940) or by `_left_off`, so nothing changes for the wave folds.
- `_merge` resets the tree on any failure (`integrate.py:2190`), and `_reset_tree` raises `IntegrationTreeError` if that reset fails (:2672-2677). So the conflict and no-path branches of `_refresh_line` leave HEAD at `start_ref` before the passes run, without needing their own `_reset_line`.
- `refreshed` is keyed `(repo_spec, base)` (:1005), the same key as `folded_this_run`, so `tgt in refreshed` at `flow.py:1966` matches.
- The dry-run plan line (`integrate.py:719-721` in the patch) is guarded by `refreshed is not None and start != "fresh"`. Only the carry passes `refreshed=set()` (`flow.py:1898`), so wave dry-runs print nothing new.

## Reuse / simplification lens (minor, no action needed this round)

- `template/src/pdca_harness/integrate.py:1936-1940` — `_last_changed` repeats the cut-point and `skip` setup that `_undone_paths` does at `integrate.py:2094-2103` (`_cut_point`, `since`, then the base's first-parent `rev-list` joined with `chain`). A small helper that returns `(cut, since, skip)` would let both share it. Optional: it is about six lines, and the sign-off asked to keep the patch small.
- `template/src/pdca_harness/integrate.py:875-926` — the two-attempt block is dense: about 50 lines, with `on`, `on_said`, `on_tip`, `kept.said` swaps and three `checkout -B` sites. The sign-off asked to keep the design, so I am not proposing a restructure. It is the part a later change is most likely to break. The tests that pin each branch (`test_a_fold_that_stops_*`, `test_a_gone_branch_is_reported_once_*`, (iv)/(iv-b)/(iv-c)) are what protect it.

No NEEDS-HUMAN items from this lens. The diff is clean on both lenses, apart from the two optional notes above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm merged and closed/rejected prior art for all seven affected paths through the current base — the supplied historical check covers three paths, while this snapshot's single commit and absent remotes cannot establish the remaining history (brief.md:14).
- [x] Validation — fitness-to-purpose — Accept carry-time refresh with persistent base merges and the documented preservation-check and red-base limits — these operational tradeoffs affect recovery and remain the maintainer's fitness decision (docs/07-crosscutting.md:973, :1017).
- [x] `template/src/pdca_harness/integrate.py:1879-1885` (and `docs/07-crosscutting.md:996-1000`): the warning says "deleting {line} on origin loses no bundle's work" when the removed file is an out-of-batch prerequisite's work, and following that advice silently builds the next dependent without that work.
- [x] **The default rule and the "other exception" rule give opposite answers for git failures.** Case (3) says only `_undone_paths` raising `IntegrationError` drops the refresh, and "Any other exception → propagates". The default rule says "anything not listed drops the refresh". These failures fit both rules:
- [x] **The drop-and-redo leaves the fold's multi-pass state unsaid.** Case (4) says "dropped, redone on the line as found", and Scope says "After the bundle passes… redo the bundle merges". `fold` holds per-pass state the brief never assigns:
- [x] **The recovery step after a dropped refresh is not per cause, and for leg (iii) it loses the work the brief's invariant protects.** Scope's hold text says that if the refresh is dropped, "update the conflicting PR's branch from `{base}` or delete `{branch}` on origin, then re-run". That wording only fits a conflict.
- [x] **The new hold text makes promises the code paths behind it do not keep, and sibling texts stay stale.** Scope rewrites only `flow.py:933-942`.
- [x] **The dry-run cells do not fit the stated mechanism.** Scope says the refresh is "turned on only by the carry's `_fold_lines` call (`flow.py:1913-1916`)" and that the dry-run "prints the base merge in the plan". The dry-run does not use that call:
- [x] **A red re-gate leaves a refresh in place that nothing can undo, with advice that does not fit.** Leg (v) keeps the pushed refresh and holds the carried ids with today's text and the `open` hint (`flow.py:1936`).
- [x] **Base-state cells: a rewritten base, and a base remote that is not `origin`.**
- [x] **Line citations have drifted on the target, which matters because Do must cite path:line.** Scope places the refresh by line number, but these differ on the target:
- [x] **The brief's test blast radius is wrong: at least eight more tests in another file pin the behaviour it changes.** The criterion says "**Two existing tests change**", and Do and the C4 gate will trust that. `template/tests/test_stack_squash_merge.py` drives the same shape: an earlier run's line, then a squash-merge moves `main`, then a re-run carries onto the line, and a clean refresh puts the merge on the line.
- [x] **Hidden second behaviour change: the #626 squash-merge hold and its docs change too, and the brief does not scope them.** The brief treats the refresh as a #655 fix and rewrites only the hold at `flow.py:933-942` and the docs at `docs/07-crosscutting.md:806-813` and :949-958. The same refresh also changes the "drop the edge" path:
- [x] **A kept refresh can make a green carry red with no way back, and the hold gives the wrong step.** Cases (6) and leg (v) keep the refreshed line after a red re-gate, because `_fold_lines` re-gates after the push (`flow.py:1369-1381`). This conflicts with the brief's own promise that "nothing the carry does today for a case the refresh does not touch changes".
- [x] **The "drop on any skip" rule blames the refresh for skips it didn't cause.** Scope and case (4) drop the refresh if "any bundle of `clean` was skipped on the refreshed line", with a warning that it is "the bundle left off". The fold also skips for reasons unrelated to the base: a gone branch whose PR isn't merged (`integrate.py:1440-1444`), or a branch that conflicts with the line as found.
- [x] **"Redo the bundle merges" under-specifies a fold that keeps per-attempt state, and only part of that state is tested.** `integrate.fold` fills the caller's `skipped`, `holds`, `clashes` and `carried` in place (:678, :669-696, :727, :748). It also keeps `dropped`, `failed`, `work` and `conflicting` locally (:626-630), and its #672 restart goes back to `start_ref` (:701).
- [x] **Several line citations don't match the target source, although the brief requires Do to mirror them.** In `template/src/pdca_harness/integrate.py`:
- [x] **The tracker record and the dependency declarations could not be checked, so the human must judge the thread.** This sandbox holds only `brief.md`: there is no `notes.json`, `sources/` or `dependency-state.json`. As a result:
- [x] size backstop — this slice is behaving oversized: patch is 145 KB (threshold 125 KB); 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): rebuild on current main: #952 conflicts
- By / date: Eduard R. / 2026-12-08

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 15 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

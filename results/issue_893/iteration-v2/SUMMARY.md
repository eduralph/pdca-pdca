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

Review the pre-wave refresh of a continued stack integration line onto the current base, preserving fold history and carried work when a refresh must be dropped.

Source citations are relative to `$PDCA_TARGET` (`target/`); evidence-log citations are relative to this review directory. The target matches `patch.diff` (`git apply --reverse --check` passed), with no target-state caveat.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The stale-line symptom, append-only invariant, fallback behavior, and exclusions are falsifiable; the documented carry boundary matches that scope (brief.md:3; docs/07-crosscutting.md:956). |
| C2 Reproduction (red pre-fix) | PASS | Stashing only the two production files while retaining the regression tests produced 30 assertion failures across 146 tests, including the dependent remaining unbuilt; no import errors (review-red.log:282; template/tests/test_flow_continued_line_refresh.py:259). |
| C3 Change | PASS | The change stays within carry/fold behavior, its recovery text, documentation, and affected tests; wave folds retain the default without refresh (template/src/pdca_harness/flow.py:1376; template/src/pdca_harness/integrate.py:805). |
| C4 Verification (red→green) | PASS | Restoring the production stash made all 146 focused tests pass; independent results reproduce the frozen gate's red→green evidence (review-green.log:154; gate-logs/C4-verify.log:678). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Correct recovery classification when the initial ancestry read fails — a carried branch can still bring in the base, but a red re-gate then gives ineffective PR-reopening advice; reproduced with real Git (template/src/pdca_harness/integrate.py:804; template/src/pdca_harness/integrate.py:916; template/src/pdca_harness/flow.py:1961; review-read-failure-probe.log:2). |
| T1 Structure | PASS | Attempt-local results and thread-local output buffering preserve deterministic selection inside the existing locked fold, with one push of the selected result (template/src/pdca_harness/integrate.py:361; template/src/pdca_harness/integrate.py:387; template/src/pdca_harness/integrate.py:838; template/src/pdca_harness/integrate.py:904). |
| T2 Shape | PASS | Independently reran whitespace checking, docs lint, and the 70-page site render with internal-link audit; all passed, consistent with both frozen docs gates (gate-logs/T2-docs.log:11; gate-logs/host-ci-docs.log:11). |
| T3 Runtime | PASS | Independently reran all 2,966 offline driver tests: OK, two skips; the unavailable local Copier coverage is supported by the frozen log's 52 executed root-suite tests, not claimed as independently rerun (review-suite.log:1975; gate-logs/T3-suite.log:83). |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the deferred row explicitly owes the substantive audit to the mandatory publish-time rerun (gate-logs/T4-contribution.log:10). |
| T5 Judgment | NEEDS-HUMAN | Confirm current merged and closed/rejected prior art by affected path — the brief records the November 2 search and rejected rounds, but this one-commit snapshot has no remotes or historical PR evidence to establish that the result is still current (brief.md:14; review-prior-art.log:1). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Complete the prescribed human-started live GitHub validation and accept the documented revert-detection and push-before-re-gate limits — real GitHub was not exercised, so host behavior rests on real local Git with stubbed gh (CONTRIBUTING.md:41; AGENTS.md:14; docs/07-crosscutting.md:1007). |

The builder-fixable concern is a missed combination of two covered cases: a failed refresh ancestry read and a carried branch bringing the base in before a red re-gate. `behind` starts false and stays false when `_in_line` raises (integrate.py, full path above, lines 804–809). The final ancestry check subsequently succeeds and the warning correctly says the base reached the line through a carried bundle, but recording the target in `refreshed` still requires `behind` to be true. The flow consequently selects the old `open` hint. In the probe, the pushed line contains the current main tip, yet W's already-open PR is told to reopen; the hold omits the base-merge explanation and line recovery step (review-read-failure-probe.log:2–7). Preserve the distinction between an unknown initial read and a confirmed current line, establish whether the selected attempt actually added the base, and cover this combination with a regression test. Merely treating every successful final read as a new base merge would misclassify lines already current before the fold.

Reproduce from this review directory; all temporary files stay inside its provided root:

```bash
TMPDIR="$PWD/reviewer-tmp" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=target/template/src:target/template/tests python3 - <<'PYPROBE'
from test_flow_continued_line_refresh import ContinuedLineRefresh
from pdca_harness import flow
x = ContinuedLineRefresh()
x.setUp()
try:
    old, batch, d = x._v_updated_then_g_gone()
    x.cfg.regate_between_waves = True
    patch, hit = x._fails_once(
        "_in_line", lambda _wt, rev, *a, **k: rev == "origin/main")
    x._run([d], batch, patches=[patch, (flow.gates, "run_integration",
                                      lambda *a, **k: {"overall": "fail"})])
    assert len(hit) == 1
    assert x.fx._ancestor(x.fx._tip("main"), x.fx._tip(x.line))
    print(x.err)
finally:
    x.doCleanups()
PYPROBE
```

This exercises the existing production fold and flow; only the one failed read and red gate are injected. The original regression imports production modules directly, also confirmed by AST inspection and the frozen production-path scanner (template/tests/test_flow_continued_line_refresh.py:40; gate-logs/C5-prod-path.log:10). The C5 symptom-guard smell-test finds no optional-capability probe hiding a load-time cause.

The instance-scoped gate wrappers are unavailable here. Their captured logs are readable: the production-path scanner reports its import check; both docs gates report clean lint and links; the root suite reports executed Copier render/update cases; and T4 explicitly defers to publish. Local Copier is absent, which limits this independent rerun without invalidating the captured root-suite evidence. No concrete `INTEGRATION.md` is supplied in the target; its `.jinja` template contains no additional instantiated human-only rules.

For the live check, a human must follow `CONTRIBUTING.md:49`: run the tool's preflight, then setup/run/judge in a harness-approved work directory using the sandbox credentials. Review the resulting report for complete PASS observations. This reviewer did not perform external mutations. The task's offline criterion is exercised, but that does not discharge the project's separate live-host instruction.

The production stash was popped successfully; no source or test changes were made by this review. This report is advisory and does not gate acceptance.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue_893 (refresh a continued stack line onto the current base)

I tried to break the evidence, the mechanism, and the gate claims. I found one small, reproducible flaw (a duplicate stderr line under a flaky `gh`, which the docs say cannot happen) and one minor deviation from the brief. The fix itself held up against every attack below.

## Findings

- NEEDS-HUMAN [impl] — The discarded attempt's output still leaks to stderr. `template/src/pdca_harness/merged.py:159` prints `merged: could not read PR state for …` directly to stderr, not through `integrate._say`. `merged.merged_head` is called inside the bundle passes, through `_gone_branch` (`template/src/pdca_harness/integrate.py:1608`) and `_owned` (`integrate.py:2026`), so it prints once in each attempt. **Concrete failing case (reproduced, probe in `probe/probe_dup.py`):**
  - Setup: batch `[W, G, D]`. W is on the line. G's PR merged with a merge commit and its branch was deleted. main then moved (`m.txt`).
  - `gh pr view …/G` succeeds for the carry's own check (`_finished_head`) and fails after that, as during a rate limit or a network blip.
  - Result: G is left off in both attempts, both attempts run, and attempt B stands. Stderr has the `merged: could not read PR state for G (…); treating as not merged` line **twice**, one copy from the discarded attempt.
  - This contradicts two claims:
    - The docs: "only what it said about them on the line it pushes is printed" (`docs/07-crosscutting.md:981-982`).
    - The fold docstring: "whose stderr lines alone are printed" (`integrate.py:585`).
  - It is also the part of the round-1 finding ("any other print on the merge path does the same") that is still open.
  - Low priority: it needs `gh` to fail partway through the run. The cheapest fix is to narrow both claims to "what the fold itself says". The fuller fix is to hold back `merged_head`'s message in the same per-attempt buffer.
- Minor deviation from the brief, not tagged because it does no harm: the brief says "a failed `checkout -B` raises as :701-702 does". In the refreshed attempt, though, a failed `checkout -B` (`integrate.py:791-792`, a #672 restart) is caught by the `except IntegrationError` at `integrate.py:824` and treated as a dropped refresh. Nothing is lost: attempt A then resets the tree and checks out again (`integrate.py:832-834`), and raises if that fails. The behaviour differs from the brief's wording, but it is no less safe.

## Attempts to refute that failed

- **Red→green evidence.** `gate-logs/C4-verify.log`, red leg:
  - 16 of the 19 new tests fail on assertions, not on import errors. The new test file imports only modules (`test_flow_continued_line_refresh.py:40`).
  - The 3 that pass without the fix are (vi), (x) and the "is not known to have" hold case. The brief says these are green today.
  - The mock-hit asserts — (ix) `broken.called` at :653, plus the `hit`/`calls` asserts at :437/:484/:492/:503 — show the failure branches are actually reached.
  - I re-ran the green leg at `$PDCA_TARGET`: `test_flow_continued_line_refresh` + `test_flow_merged_prereq_on_line`, 29 tests, OK.
  - The tests drive `flow._drive_and_act` on the real-git `StackFoldGit` fixture, so they run production code, not a copy. C5 only checks the import, but reading the test confirms the claim.
- **Refresh off means no change** (wave folds, `refreshed=None`):
  - `conflicting` is now recorded without the `clashes` guard (`integrate.py:766`), but it is only read under that guard (`:881`).
  - `_say` prints at once outside `_said_into` (`integrate.py:390-396`).
  - The `_undone_paths`→`_owned` split passes the same paths (`:2011`).
  - `has`/`note` stay inert when `behind` is False and `note` is empty (`:856`, `:861`).
  - I found no behaviour change.
- **HEAD left in the wrong place by a drop path.** `passes()` never checks out `begin` first, so this was the riskiest spot. Every way `_refresh_line` can drop the refresh puts the line back at `start_ref`:
  - a failed `_merge` is reset at `:2089`;
  - `_undone_paths` reporting removed work, or raising, calls `_reset_line` at `:1784`/`:1787` (`_reset_line` checks HEAD after the reset, `:2053`);
  - when `_in_line` raises at `:807`, nothing has been touched.
- **Choosing between the two attempts.**
  - `lost = on.off − run.off` (`:838`) matches the brief's rule (B stands when it leaves off nothing A takes).
  - Attempt B's skips and holds go into fresh dicts. Only the standing attempt's results reach the caller (`:846-848`). Only `read` is shared (#633).
  - A gone branch that is skipped on the line as found but already present on the refreshed line makes B strictly better, so B stands.
  - I could not build a case where B stands and loses a bundle A would have taken.
- **Can a refreshed line be carried again on the next re-run?** `foreign_commit` (`integrate.py:292-293`) skips merge commits and anything reachable from `base_ref`, so the refresh's own commits never trip the `line` hold. (A later force-push of the base does trip it; the brief lists that as a known limit.)
- **No force, and the #591 check.** The continue-tip check (`:680-689`) and the unforced push for a non-fresh line (`:904`) are unchanged. Test (i) checks every push to the line has no `--force`.
- **Red re-gate key.** `refreshed.add((repo_spec, base))` (`integrate.py:917`) matches the `tgt` that `flow.py:1961` tests. It is only added after a successful push, so a target where every bundle was skipped (`:897-898`) never claims a base merge.
- **Gates and reviewer.** I have no reviewer verdict in my inputs. Every `check-gates.json` row I could check against `gate-logs/` (C4, C5, T2, T3) matches its log. T3 ran 2966 tests, OK (2 skipped). I found no gate claim that the evidence does not support.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_893 (refresh a continued line onto the current base)

Scope: the production hunks in `integrate.py` and `flow.py` and the new or changed tests, read on the patched target. The four round-1 findings look fixed:
- The warning's last sentence now depends on `_in_line` on the tip that stands (`integrate.py:855-867`).
- `refreshed` is set from `behind and has` (`integrate.py:916-917`).
- Stderr from the attempt that is thrown away is buffered through `_say` / `_said_into` (`integrate.py:387-407`).
- Each of the refresh's own failure branches has a test (`test_flow_continued_line_refresh.py:480-506`), and the gone-branch duplicate is pinned (`:524-560`).

The gates are green: C4 is red before the fix and green after, and T3 passes.

I found no correctness bug that blocks this patch. Minor notes:

- NEEDS-HUMAN [impl] — `template/src/pdca_harness/integrate.py:861-867` with `:897-898`: the "refresh dropped" warning prints before the all-skipped `continue`. Take the case where `_refresh_line` drops the refresh (a conflict, a removal or a failed step), or attempt B raises, and then attempt A skips every bundle. The warning still says "This fold continues it from its tip on origin…", but the fold pushes nothing. The brief's case (4) says "Every bundle skipped in the standing attempt → nothing pushed, nothing reported, as today." One fix: move the warning after the all-skipped check, or make its last sentence say nothing is pushed in that case. This is narrow and only affects wording. No test covers it.
- `template/src/pdca_harness/integrate.py:760`: inside `passes()`, the #674 same-wave clash writes straight into the caller's `held_out`. It is not attempt-local the way `skip` / `keep` are. Today nothing breaks, because only the carry passes `refreshed`, and the carry never passes `held_out`. But if a later caller ever enabled both, the attempt that is thrown away could leave holds behind. The `refreshed` docstring (`integrate.py:~598-620`) could say that the two flags are not meant to be combined, or an assert could enforce it. This is an advisory note only.
- Reuse: `_last_changed` (`template/src/pdca_harness/integrate.py:1840-1843`) repeats the "cut point → `since` → first-parent `skip` set" steps from `_undone_paths` (`:1996-2005`). The same steps already appear a third time at `:2424-2427`. A small helper that returns `(cut, since, skip)` would keep the three in step. Optional; leaving it as is causes no bug.
- Simplification, optional: in the two-attempt block (`integrate.py:816-848`), `said = on_said` at `:826` is overwritten at `:835` on every path except "B stands with nothing left off". It would read more clearly if assigned only in that branch. This is cosmetic.

The test coverage looks solid. Each brief leg (i)-(x) has a test, and the failure-path tests check that the test double was actually hit (`assertTrue(hit)` / `broken.called`). That means they can fail.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Correct recovery classification when the initial ancestry read fails — a carried branch can still bring in the base, but a red re-gate then gives ineffective PR-reopening advice; reproduced with real Git (template/src/pdca_harness/integrate.py:804; template/src/pdca_harness/integrate.py:916; template/src/pdca_harness/flow.py:1961; review-read-failure-probe.log:2).
- [ ] T5 Judgment — Confirm current merged and closed/rejected prior art by affected path — the brief records the November 2 search and rejected rounds, but this one-commit snapshot has no remotes or historical PR evidence to establish that the result is still current (brief.md:14; review-prior-art.log:1).
- [ ] Validation — fitness-to-purpose — Complete the prescribed human-started live GitHub validation and accept the documented revert-detection and push-before-re-gate limits — real GitHub was not exercised, so host behavior rests on real local Git with stubbed gh (CONTRIBUTING.md:41; AGENTS.md:14; docs/07-crosscutting.md:1007).
- [ ] The discarded attempt's output still leaks to stderr. `template/src/pdca_harness/merged.py:159` prints `merged: could not read PR state for …` directly to stderr, not through `integrate._say`. `merged.merged_head` is called inside the bundle passes, through `_gone_branch` (`template/src/pdca_harness/integrate.py:1608`) and `_owned` (`integrate.py:2026`), so it prints once in each attempt. **Concrete failing case (reproduced, probe in `probe/probe_dup.py`):**
- [ ] `template/src/pdca_harness/integrate.py:861-867` with `:897-898`: the "refresh dropped" warning prints before the all-skipped `continue`. Take the case where `_refresh_line` drops the refresh (a conflict, a removal or a failed step), or attempt B raises, and then attempt A skips every bundle. The warning still says "This fold continues it from its tip on origin…", but the fold pushes nothing. The brief's case (4) says "Every bundle skipped in the standing attempt → nothing pushed, nothing reported, as today." One fix: move the warning after the all-skipped check, or make its last sentence say nothing is pushed in that case. This is narrow and only affects wording. No test covers it.
- [ ] **The default rule and the "other exception" rule give opposite answers for git failures.** Case (3) says only `_undone_paths` raising `IntegrationError` drops the refresh, and "Any other exception → propagates". The default rule says "anything not listed drops the refresh". These failures fit both rules:
- [ ] **The drop-and-redo leaves the fold's multi-pass state unsaid.** Case (4) says "dropped, redone on the line as found", and Scope says "After the bundle passes… redo the bundle merges". `fold` holds per-pass state the brief never assigns:
- [ ] **The recovery step after a dropped refresh is not per cause, and for leg (iii) it loses the work the brief's invariant protects.** Scope's hold text says that if the refresh is dropped, "update the conflicting PR's branch from `{base}` or delete `{branch}` on origin, then re-run". That wording only fits a conflict.
- [ ] **The new hold text makes promises the code paths behind it do not keep, and sibling texts stay stale.** Scope rewrites only `flow.py:933-942`.
- [ ] **The dry-run cells do not fit the stated mechanism.** Scope says the refresh is "turned on only by the carry's `_fold_lines` call (`flow.py:1913-1916`)" and that the dry-run "prints the base merge in the plan". The dry-run does not use that call:
- [ ] **A red re-gate leaves a refresh in place that nothing can undo, with advice that does not fit.** Leg (v) keeps the pushed refresh and holds the carried ids with today's text and the `open` hint (`flow.py:1936`).
- [ ] **Base-state cells: a rewritten base, and a base remote that is not `origin`.**
- [ ] **Line citations have drifted on the target, which matters because Do must cite path:line.** Scope places the refresh by line number, but these differ on the target:
- [ ] **The brief's test blast radius is wrong: at least eight more tests in another file pin the behaviour it changes.** The criterion says "**Two existing tests change**", and Do and the C4 gate will trust that. `template/tests/test_stack_squash_merge.py` drives the same shape: an earlier run's line, then a squash-merge moves `main`, then a re-run carries onto the line, and a clean refresh puts the merge on the line.
- [ ] **Hidden second behaviour change: the #626 squash-merge hold and its docs change too, and the brief does not scope them.** The brief treats the refresh as a #655 fix and rewrites only the hold at `flow.py:933-942` and the docs at `docs/07-crosscutting.md:806-813` and :949-958. The same refresh also changes the "drop the edge" path:
- [ ] **A kept refresh can make a green carry red with no way back, and the hold gives the wrong step.** Cases (6) and leg (v) keep the refreshed line after a red re-gate, because `_fold_lines` re-gates after the push (`flow.py:1369-1381`). This conflicts with the brief's own promise that "nothing the carry does today for a case the refresh does not touch changes".
- [ ] **The "drop on any skip" rule blames the refresh for skips it didn't cause.** Scope and case (4) drop the refresh if "any bundle of `clean` was skipped on the refreshed line", with a warning that it is "the bundle left off". The fold also skips for reasons unrelated to the base: a gone branch whose PR isn't merged (`integrate.py:1440-1444`), or a branch that conflicts with the line as found.
- [ ] **"Redo the bundle merges" under-specifies a fold that keeps per-attempt state, and only part of that state is tested.** `integrate.fold` fills the caller's `skipped`, `holds`, `clashes` and `carried` in place (:678, :669-696, :727, :748). It also keeps `dropped`, `failed`, `work` and `conflicting` locally (:626-630), and its #672 restart goes back to `start_ref` (:701).
- [ ] **Several line citations don't match the target source, although the brief requires Do to mirror them.** In `template/src/pdca_harness/integrate.py`:
- [ ] **The tracker record and the dependency declarations could not be checked, so the human must judge the thread.** This sandbox holds only `brief.md`: there is no `notes.json`, `sources/` or `dependency-state.json`. As a result:
- [ ] T5 Judgment — Confirm the current merged and closed/rejected prior-art result by affected path — the brief records a 2026-11-02 check of the production/docs paths, but this single-commit snapshot cannot establish intervening history or PR overlap, including the changed tests; brief.md:14.
- [ ] `template/src/pdca_harness/integrate.py:1725` and `docs/07-crosscutting.md:978-981`: following the conflict warning's own step brings the same warning back on the next re-run. Probe on the (ii) setup:
- [ ] `template/src/pdca_harness/flow.py:942-948`: in a run that has already printed "refresh dropped" (case ii), D's #655 hold still tells the user first to "re-run with the same ids … brings {line} up to date". That re-run will drop the refresh again for the same cause. Only after that does the hold point at the warning. This is the wording the brief asked for, so it is a brief-level choice and low priority. A version that says "if this run or that run reports the refresh dropped" would avoid a wasted re-run.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Correct recovery classification when the initial ancestry read fails — a carried branch can still bring in the base, but a red re-gate then gives ineffective PR-reopening advice; reproduced with real Git (template/src/pdca_harness/integrate.py:804; template/src/pdca_harness/integrate.py:916; template/src/pdca_harness/flow.py:1961; review-read-failure-probe.log:2).; The discarded attempt's output still leaks to stderr. `template/src/pdca_harness/merged.py:159` prints `merged: could not read PR state for …` directly to stderr, not through `integrate._say`. `merged.merged_head` is called inside the bundle passes, through `_gone_branch` (`template/src/pdca_harness/integrate.py:1608`) and `_owned` (`integrate.py:2026`), so it prints once in each attempt. **Concrete failing case (reproduced, probe in `probe/probe_dup.py`):**; `template/src/pdca_harness/integrate.py:861-867` with `:897-898`: the "refresh dropped" warning prints before the all-skipped `continue`. Take the case where `_refresh_line` drops the refresh (a conflict, a removal or a failed step), or attempt B raises, and then attempt A skips every bundle. The warning still says "This fold continues it from its tip on origin…", but the fold pushes nothing. The brief's case (4) says "Every bundle skipped in the standing attempt → nothing pushed, nothing reported, as today." One fix: move the warning after the all-skipped check, or make its last sentence say nothing is pushed in that case. This is narrow and only affects wording. No test covers it.. Deferred, not addressed here: 16 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-11-12

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 15 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

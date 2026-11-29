# Result — issue 911 / squash-hold-not-checked-step-for-conflicts-seam

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: In stack mode, when an out-of-batch prerequisite P was squash- or
  rebase-merged and its publish record never counts as merged, `_runnable` tells the
  dependent D to drop the edge to P. It gives the "this run did not check that line …
  delete it if it is there" step only when D is also held for something else:
  `flow.py:915` (`elif (unjudged and unmet) or carryable:`) on `origin/main` 43b112c.
  `unjudged` is set at `flow.py:873` (the `else` of the `:865` test) both when D's line
  has no recorded tip and when D is not on the line at all, so `unmet` is standing in for
  "D is on a line". When D's only other tie is a `Conflicts with` edge to a finished id
  that is named in the run, that edge keeps D on the run's line (`_closure_members`,
  `flow.py:1150-1152`), and the re-run continues the older line. D's line then reads
  only "drop issue_P from issue_D's brief, then re-run". After following it, D reaches
  COMPLETE on a tip without P's merge commit, with no warning, because once the edge is
  dropped nothing checks that line for the merge (`integrate.py:1489-1496`, the
  `DROP_PREREQ` comment). Reproduced at Plan on `main` 43b112c.
- Success criterion: On the `StackFoldGit` real-git fixture (class at
  `template/tests/test_integrate_stack_bases.py:126`; `test_stack_squash_merge.py`
  loads that module as `sb` and uses `sb.StackFoldGit()`, `:76`), `gh` stubbed, driven
  through `flow._drive_and_act` as the existing `ReissueCarry` cases drive it, stack mode.
  "Following every printed step" means: drop from each named brief every edge the run asks
  to drop, delete on origin every line the run names to delete (skipping one that is not
  there), re-run the batch the run prescribes.
  (a) R finished in an earlier run (`_finished("R")`, as `_line_older_than_the_merge`,
  `:1257`, makes it) and named in this run, so D's `Conflicts with: R` is a seam at
  `flow.py:1150-1152` (an R that is an ordinary in-batch bundle takes the `:1153-1156`
  path instead and does not exercise the defect). An older line of batch `R, D` on origin
  holds R. P is out of batch, has a never-counting record, and is squash-merged. D has
  `Depends on: P` and `Conflicts with: R`. The carry's fold fails (mocked, as
  `test_a_fold_that_failed_leaves_the_line_not_checked`, `test_stack_squash_merge.py:1501`,
  does). D is not built, and D's hold line names the run's line for batch `R, D`, says
  this run did not check it, and says to delete it on origin if it is there. Following
  every printed step (drop P from D's brief, delete the named line, re-run `R, D`), D
  reaches COMPLETE on a tip that has P's merge commit.
  Why D is on the line in leg (a) even though the fold fails: R is in `finished`
  (`_finished_named`, `flow.py:3270`), a list built once before the carry; `_carry_finished`
  only reads it (no remove/pop), and each wave passes it to `_base_plans` (`:3315`), which
  builds the conflict map from `[*bundles, *finished]` (`:1174`). So D's plan is the
  `:1150-1152` seam string and D is in `on_line` (`:3317`). The failed fold sets no
  `integ[tgt]` (the `except` at `:1917-1921`; it is set only at `:1938`), so `lines` has no entry for the target and `:865` falls to
  `unjudged = True`. The new leg should assert D's hold line, not internal state; the red
  run at Plan already showed the drop-only line for this D.
  (a2) Control, unchanged: a D with no edge that keeps it on a line, held for nothing
  else, is told only to drop the edge
  (`test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked`, `:1635`,
  stays green; it calls `_runnable` via `_judge` with no `lines` and `on_line` None).
  (a3) Control, unchanged: a D kept off the line THIS run because a prerequisite it names
  was not built, which the re-run will build with it, still gets the not-checked step
  through today's `unjudged and unmet` path
  (`test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run`, `:1529-1545`,
  asserts it at `:1539` and stays green).
  (d) The rest of `test_stack_squash_merge.py` and `test_flow_*` stay green. Any existing
  assertion the change deliberately replaces is updated, not deleted, and listed in
  build-notes with why.
  (e1) `docs/07-crosscutting.md:935-941` no longer says the not-checked step comes only
  "because it is held for something else too". It says the step goes to a dependent that
  is on the run's line (by any seam) whenever that line was not checked. Judged by the
  reviewer, not C4.
- Repo + branch target: eduralph/pdca-harness @ main   (main only: #626's code,
  ae429de, is not on `release/0.59`; checked with `git merge-base --is-ancestor`; INTEGRATION §2)
- Scope (one logical fix) / out of scope: `_runnable`'s stack-mode squash hold branch
  in `template/src/pdca_harness/flow.py` (`:865-873` and `:901-925`): split `unjudged` into
  "line has no recorded tip / not checked" vs "D not on the line"; ADD a path that gives the
  not-checked delete step when D is on a line now (this run's `on_line`, `flow.py:3317`,
  passed in at `:3336`; or `on_line` None with a line for the target in `lines`) and that
  line was not judged, with no `unmet` gate. This is OR'd onto today's condition at `:915`,
  not swapped in for it: `(unjudged and unmet) or carryable` keeps giving the step where it
  does today (leg a3), so no D that gets the step today loses it. The line named is the one today's code names
  (`integrate.integration_branch(cfg, base, asked | set(carryable))`, `flow.py:916`). When
  D's hold also offers ids to name (`carryable` non-empty), keep today's naming at `:916` /
  `:922-925` unchanged: which lines to name for the "name O" and "wait" re-runs is
  #912's. Leg (a) has no `carryable`.
  Plus the `docs/07-crosscutting.md:935-941` sentence. / Out of scope (#912 of this
  split): WHICH line is named, i.e. any shared "batch minus re-issued ids plus named ids"
  computation; the carry (`_carry_finished`) and fold-stop (`integrate._gone_branch`) line
  names; two-target and multi-site batches; the "edge to an id the re-run adds" part of the
  forecast; the docs text at `docs/07-crosscutting.md:832-841`. Also out of scope, as in the
  parent: the root-cause option (recording dropped prerequisites), checking a dependent's
  branch was updated, merge mode, any change to when a dependent is held or built.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: pass — C4 PASS — red without the fix, green with it
- C5 added test exercises production, not a copy: pass — patch adds no new test file — nothing to assert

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

Review #911: ensure a dependent kept on an unchecked stack line by a conflict seam receives the delete-line recovery step before dropping a squash-merged prerequisite.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The recovery invariant and controls are falsifiable, with branch naming explicitly reserved for #912; brief.md:60, brief.md:79; template/src/pdca_harness/integrate.py:1848. |
| C2 Reproduction (red pre-fix) | PASS | Independently stashing only production changes produced three assertion failures, including COMPLETE on a tip missing P's merge; review-red.log:154, review-red.log:197; template/tests/test_stack_squash_merge.py:1604. |
| C3 Change | PASS | The accepted scope is respected and existing off-line recovery remains available; template/src/pdca_harness/flow.py:1304, template/src/pdca_harness/flow.py:1371; docs/07-crosscutting.md:1015. |
| C4 Verification (red→green) | PASS | Restoring production changes made all 119 tests pass, including both conflict-seam recovery cases and the no-tip control; review-green.log:154; template/tests/test_stack_squash_merge.py:1554, template/tests/test_stack_squash_merge.py:1581, template/tests/test_stack_squash_merge.py:1794. |
| C5 Causal adequacy | PASS | The failure-producing topology now recovers to a tip containing the merge, while no-line and left-unbuilt controls pass; template/tests/test_stack_squash_merge.py:1604, template/tests/test_stack_squash_merge.py:1697, template/tests/test_stack_squash_merge.py:1529. |
| T1 Structure | PASS | Line membership remains derived from the existing seam plans, with no new persistence, host mutation, or control-flow authority; template/src/pdca_harness/flow.py:1304, template/src/pdca_harness/flow.py:3936. |
| T2 Shape | PASS | The documentation now covers any seam and retains the temporarily off-line case; lint, 70-page render/link audit, and six checker tests passed independently; docs/07-crosscutting.md:1013; review-docs.log:2; review-doc-checkers.log:9. |
| T3 Runtime | PASS | All 466 flow tests passed independently; frozen evidence records 52 root and 3029 driver tests passing, while the local root rerun lacked importable copier; review-flow.log:472; gate-logs/T3-suite.log:83, gate-logs/T3-suite.log:2062; review-root.log:6. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted after Check; the substantive audit must run at publish, as recorded in gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm the path-based prior-art conclusion remains valid at the actual base, including closed/rejected work — brief.md:111 records a search at 43b112c, but the supplied single-commit snapshot cannot independently establish that history. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the operator recovery workflow for this bounded #911 fix — real-Git tests demonstrate safe recovery when the printed steps are followed, while broader branch naming and automatic prerequisite retention remain outside this change; template/tests/test_stack_squash_merge.py:1595; brief.md:91. |

Source citations above are relative to `$PDCA_TARGET` (`target/`); brief and log citations are relative to this review directory. The target was readable, matched the supplied patch, and was restored after the production-only stash/pop. No target-state defect was found.

Independent reproduction used `cd target/template && PYTHONPATH=src python3 -m unittest tests.test_stack_squash_merge`, first with only `template/src/pdca_harness/flow.py` stashed, then restored. Both legs ran 119 tests: three failures before, none after. The first conflict-seam test catches the missing advice; the additional R/E/D topology also demonstrates the forbidden ancestry outcome before the fix and its correction afterward (template/tests/test_stack_squash_merge.py:1581). Existing assertions were retained: the old no-line/no-tip case was split so absent and other-target lines still assert drop-only advice, while a present line without a recorded tip now asserts the required warning (template/tests/test_stack_squash_merge.py:1794).

The production-path scanner's frozen result is explicitly a no-op because no test file was added (gate-logs/C5-prod-path.log:10). Independent inspection confirms these cases invoke production `flow._drive_and_act` through the existing harness (template/tests/test_stack_squash_merge.py:594), and the red leg proves they detect the defect. The C5 capability-probe smell-test does not fire: the new predicate separates existing domain facts; it introduces no optional-capability probe or load-time fallback (template/src/pdca_harness/flow.py:1304).

Independent runtime coverage also ran `PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_flow_*.py'` from `target/template`: 466 tests passed. Docs lint, site rendering with `--check`, the six `.github/docs-check` tests, relative-link checking (629 links, zero broken), and ADR-index checking (14 ADRs, zero problems) passed. `git diff --check` was clean.

The instance-root gate wrappers are unavailable here as expected; their frozen logs were inspected. The local root-suite attempt exited 77 because this interpreter cannot import copier (review-root.log:6), a reviewer-host limitation rather than a patch defect. The frozen root log explicitly shows render and update-compat cases executing successfully (gate-logs/T3-suite.log:39, gate-logs/T3-suite.log:67). No undischarged external dependency was identified: the brief specifies none, and its required real-Git/stubbed-gh topology actually exhibits the forbidden failure in the independent red run.

The brief documents prior-art searches by affected path across merged history and closed/unmerged work (brief.md:111). Running `git -C target log --oneline --all -- template/src/pdca_harness/flow.py template/src/pdca_harness/integrate.py template/tests/test_stack_squash_merge.py docs/07-crosscutting.md` returned only `b4dac2e pre-fix base 69ebb8d74ac46a89ae1c3e616711c133330b60f2`; there are no configured remotes. This limits independent prior-art confirmation and is the decision carried by T5, not an implementation finding.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_911

No correctness bugs found in this diff, and nothing to reuse or simplify. No NEEDS-HUMAN items.

What I checked (all lines on `$PDCA_TARGET`, patched tree):

- `template/src/pdca_harness/flow.py:1304` — the new `here` matches the old judged-branch test exactly. Before, it was `on_line is None or d.name in on_line`. Inside `line and line[1] and here`, `line is not None` is already implied by `line`, so the judged path (`stale`) acts the same as before. Only the `else` arm changes.
- `template/src/pdca_harness/flow.py:1313-1316` — `unchecked` is set only when D is on a line now (a seam in `on_line`, or `on_line` None with a line recorded for D's target) and that line was not judged. A D that a seam keeps off the line (`on_line` set, D not in it) still gets `unjudged` alone, so the a2 control (`flow.py:1278`-style off-line case) keeps the drop-only step. A str plan in `_base_plans` (`flow.py:1728`) means "the seam that keeps it on the run's line", so `on_line` membership is the right "on a line" test.
- `template/src/pdca_harness/flow.py:1371` — the new path is added with OR onto `(unjudged and unmet) or carryable`, not swapped in. So no D that got the not-checked step before loses it (a3). The branch it names is unchanged (`integration_branch(cfg, base, asked | set(carryable))`), as the brief's scope asks.
- Dry run: the `on_line is None` + no-tip case (`lines={tgt: (branch, None)}`, built at `flow.py:3955-3956`) now gives the delete step where it used to give drop-only. In a real dry run this cannot fire, because `_uncounted_squash` returns "" under the stub publisher (`flow.py:1555`), so `squashed` stays empty. The docstring note at `flow.py:1211` ("no recorded tip: a dry-run … judged as before") still holds. The test at `template/tests/test_stack_squash_merge.py:1794-1810` that was changed on purpose covers the non-dry-run form of that state. The brief's invariant lists "no recorded tip" as not checked, so this is intended.
- Tests (`template/tests/test_stack_squash_merge.py:1547-1607`): both new legs run the failing fold through `_drive_and_act`, follow only the steps that were printed (the delete happens only when the line says to delete), and then assert COMPLETE plus P's merge commit being an ancestor. Pre-fix, the missing delete step leaves the older line in place, so the ancestor assertion goes red. C4 confirms red pre-fix / green post-fix. Small style point, not a defect: the tests set `self.err = said` (`:1578`, `:1606`) so that `_assert_told_line_not_checked` can re-read the first run's line after the re-run has overwritten `err`. It works, but a `said`-taking variant of the helper would be clearer. Not worth a round trip.
- Docs (`docs/07-crosscutting.md:1012-1018`) match the code's new condition: any seam, held for something else or not, plus the unbuilt-prerequisite case.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the path-based prior-art conclusion remains valid at the actual base, including closed/rejected work — brief.md:111 records a search at 43b112c, but the supplied single-commit snapshot cannot independently establish that history.
- [x] Validation — fitness-to-purpose — Accept the operator recovery workflow for this bounded #911 fix — real-Git tests demonstrate safe recovery when the printed steps are followed, while broader branch naming and automatic prerequisite retention remain outside this change; template/tests/test_stack_squash_merge.py:1595; brief.md:91.
- [x] **The tracker record is missing from the inputs.** The sandbox holds only `brief.md` (and no `notes.json`, `sources/` or `dependency-state.json`), so I could not check the problem statement against the #911 / #861 thread, look for a maintainer constraint or a failed earlier attempt, or confirm that `Conflicts with: 865` resolves to a real bundle and what state it is in. The brief's code citations do check out against the target: `flow.py:865-873`, `:915-916`, `:1150-1152`, `:3317`, `:3336`, `integrate.py:1489-1499`, the docs at `07-crosscutting.md:935-941`, and the tests at `:1257`, `:1459`, `:1501`, `:1635`. So the root-cause framing holds up against the code, but it has not been checked against the thread. The human should check #911's comments and the state of #865 at sign-off.
- [x] **The Cases table contradicts a test that leg (d) says must stay green.** `test_a_prerequisite_left_unbuilt_keeps_d_off_the_line_only_this_run` (`test_stack_squash_merge.py:1529-1545`) asserts `_assert_told_line_not_checked` (`:1539`) for a D that is **not** on the line this run. Its prerequisite E was not built, so `_closure_members` skips E (`flow.py:1153`, `n not in built`) and D's plan is the real base (`[]`), which keeps D out of `on_line` (`:3317`). Today that D gets the step only through `(unjudged and unmet)` (`flow.py:915`; `unmet` holds E). The brief's Cases say "Never counts, D on its own base or the real base → drop step only". The Scope says to give the step "when D is on a line now … with no `unmet` gate" and to split `unjudged` into "not checked" vs "D not on the line". Read literally, that turns `:1539` red. The brief has to say clearly that the new on-line condition is **added** with OR to today's `unjudged and unmet` path, not swapped in for it. It also needs a case for "D off the line this run because a prerequisite was held or unbuilt, but the re-run will put it on the line". That case is the same fact the defect is about ("a re-run may continue one"), and the Invariant's wording ("a dependent that this run puts on a line") leaves it out.
- [x] **The fail-closed clause has no definition you can test, and it pulls against leg (a2).** Cases: "Fail-closed: when the run cannot tell whether D is on the line, give the step." The Scope defines "on a line" as D in `on_line`, or `on_line` None with a line for the target in `lines`. Under that definition the run can always tell, so the clause has no state it applies to, and no leg tests it. If Do reads it more broadly (for example, `on_line is None` with `lines` None counts as "cannot tell"), then `test_a_bundle_held_for_nothing_else_is_not_told_the_line_was_not_checked` (`:1635-1640`, `_judge` with no `lines` and the default `on_line=None`) turns red. That is the a2 control. Either remove the clause or name the exact state it covers and add a leg for it.
- [x] **Leg (a) only works if the fold-failed R is still in the `finished` list given to `_base_plans`. The brief assumes this without checking it.** When the fold fails, `integ[tgt]` / `folded_tips[tgt]` are never set (`flow.py:1917-1919`; the assignment is only at `:1939`). So `lines` has no entry for the target, and "on_line None with a line in lines" cannot fire. Leg (a) therefore depends entirely on D being in `on_line`, which needs `_closure_members` to return the `:1150-1152` seam string for the held R. The brief says the seam applies, but does not show that a carry-held R stays in `finished` (`_base_plans`, `:1180-1182`) and is not dropped with the held ids. If R is dropped, D's plan becomes `[]` and the planned fix gives no step for leg (a). The brief should cite where `finished` is built for the wave loop, or the repro's red run should record that D appears in `on_line`.
- [x] **The Repo + branch target, the success criterion and the scope are otherwise sound.** Leg (a) has a red→green check (`fx._ancestor(oid, seen["issue_D"][1])`) and a concrete repro that went red at Plan. The out-of-scope list (line naming → #912, carry/fold-stop lines, docs `:832-841`) separates a real second change. The e1 docs edit is the matching documentation for the same behaviour, not a drive-by change. I tried to fault the target (`main` only, because #626's ae429de is not on `release/0.59`) and the scope split, and could not.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-11-09

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Merge order: merge #911's PR only after #865's PR #925 (this patch is stacked on #865's integration, 69ebb8d).
- Follow-up: add a required status check (CI job) that blocks merging a PR that says "merge after #N" while #N is still open, so stacked PRs can't land out of order (from #911 → #925).

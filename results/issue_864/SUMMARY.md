# Result — issue 864 / merge-wave-holds-unpushed-republish

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: In merge mode (`[driver] wave_mode = "merge"`), a non-final wave's bundle P that was rebuilt this run (iterate-do) and whose re-publish failed before its push is still readied and merged at the wave boundary, on the OLD PR head of a rejected earlier attempt. `flow.py` calls `merge.merge_wave(cfg, complete, …, pushed=pushed)` for every COMPLETE member (`template/src/pdca_harness/flow.py:3473-3474`); `merge_wave` (`template/src/pdca_harness/merge.py:161-176`) uses `pushed` only to decide `mark` (the `merge_eligible` marker) and still calls `_merge_one` for P; `_merge_one` reads the stale `publish.json` (the earlier attempt's PR), readies it (`merge.py:874-875`, `gh pr ready`) and, with a green rollup, merges it. The next wave then builds on content that is not the accepted work. The test helper `_rebuilt_and_its_publish_failed` (`template/tests/test_merge_resume_stranded_prereq.py:1378-1392`) documents today's behaviour: "the wave boundary attempts the old PR, on the old record. That is red, so nothing merges" — only a red rollup stops it. #839 (PR #859) closed the same old-head risk on the pre-wave walk with the patch-hash guard; the in-run wave boundary is still open. Stack mode already holds this case: `integrate.unpublished(accepted, pushed=pushed)` (`flow.py:3484-3493`, `template/src/pdca_harness/integrate.py:256-266`) adds the bundle to `held_unpushed`, prints one line, and `_runnable` holds its in-batch dependents (`flow.py:695-702`, the `held` argument at `flow.py:3323-3327`).
- Success criterion: Decision of the planner session 2026-11-02, for sign-off to confirm: the issue left "hold or STOP" open; this brief chooses HOLD (the run goes on without P, as stack mode does), and it applies to every unpushed shape, including the three that STOP today (red rollup; texts failed draft/T4; a first-time bundle with no record) — docs 07's "fails closed if a PR turns out non-mergeable" (`docs/07-crosscutting.md:967`) stays true for a PR the boundary ATTEMPTS; a member it does not attempt is held, named, and its dependents wait. On the offline fixture (`MergeResume`, real local git, stubbed `gh`): in merge mode, at a non-final wave boundary, a COMPLETE, patched member P whose branch this run did not push (`pushed` is a set and `P.name` is not in it — `_publish_bundle` returned False: its re-publish failed before the push, its texts failed draft/T4, or its brief has no usable target so publish skipped it) is neither readied nor merged — no `gh pr ready` and no `gh pr merge` call is made for its PR, the PR stays draft, P's commit is not on `main` — even with a GREEN rollup (the case that merges today); P is added to the SAME `held_unpushed` set the stack branch fills (`flow.py:3484-3493`), so `_runnable` holds its dependents and partners through the existing `held=` / `unpushed=` arguments (`:3323-3327`) and the run's `holds` collector reports it as `"unpushed"` (`:3566-3570`), which makes `cli._results_rc` (`cli.py:707-730`) return 3 for a run whose only hold is P, and 1 when a dependent of P is left PLANNED by that hold (rule 1 there); one stderr line names P and says: its publish pushed no branch this run, so this wave boundary did not ready or merge it and its PR (if any) is left as it is; bundles that depend on it or are its `Conflicts with` partners are held this run; the way out, worded as `_merge_way_out` words the same situation (`flow.py:1594-1660`, the "different patch.diff" branch, pinned by `test_merge_resume_stranded_prereq.py:1514`): close any open PR of an earlier attempt first, re-publish (`pdca publish <id>`) and merge the new PR by hand, or merge the PR on record by hand as it stands, then re-run — never a bare "fix it and `pdca publish`", which with an open draft makes `gh pr create` fail and the record name no PR at all (`flow.py:1604-1606`, `publish.py:425-451`); the run goes on: the wave's other pushed members are merged as today, and in the NEXT wave an in-batch bundle E with `Depends on: P` is not built and prints the existing `unmet` line `flow: issue_E skipped — prerequisite(s) not ready (P); not built on a base missing them.` (`flow.py:878-881`, `:952-954` — the line in-batch held prerequisites already produce in stack mode; NOT the `held … not merged into main` line `_held_line` matches, `:309-319`), while a next-wave bundle F with `Depends on: Q`, Q pushed and merged at the same boundary, IS built after the boundary — the proof the run went on, since an independent bundle sits in wave 0 beside P (`waves.py:239-245`) and is built BEFORE the boundary (`flow.py:3413` vs `:3470`), so "U built" proves nothing. The marker behaviour of #839 is unchanged (an unpushed P is not marked). The `Conflicts with` partner line `_runnable` prints for `unpushed` members (`flow.py:955-962`, "no line of this run holds that work … wait until their PR merges") is stack-mode wording that this bundle newly exposes in merge mode; it is made part of the fix: in merge mode the partner line says "which pushed no branch this run, so no PR of this run carries that work; not built on a base missing it. To build it, publish them (`pdca publish <id>` …) and let a merge-mode run merge them, or merge by hand, then re-run" (one `in_merge_mode` branch of that f-string; `_held_line`'s own "never a line of the run" rule, `:310-311`, applies to it).
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: At the merge-mode wave boundary, hold out of `merge_wave`/`_merge_one` every COMPLETE member whose branch this run did not push, name it on one stderr line with the way out, and let the run continue; its in-batch dependents are held by the same `held` path stack mode uses. Update the two docstrings that describe today's behaviour (`merge.py:163-169` "each PR it attempts is marked … unless this run pushed no branch for it"; the test helper `:1378-1381`) and the merge-mode paragraph of `docs/07-crosscutting.md:964-1000` (one sentence: a member whose publish pushed no branch this run is held, not attempted). Also: the `"unpushed"` hold descriptions (`flow.py:3154-3159`, `cli.py:721-723`) and the merge-mode wording of the `Conflicts with` partner line (`flow.py:955-962`). / out of scope: the pre-wave prerequisite walk (`flow._merge_prereqs`, #839 — guarded by the patch hash already); stack mode; a direct caller of `merge_wave` with `pushed=None` (keeps today's "all pushed" meaning); the dry-run (stub publisher) path; the partner-holding RULE itself (`_runnable` already holds partners of `unpushed`, #629 — only its merge-mode wording changes); any change to `_merge_one`'s own refusals; a backport to `release/0.59`.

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

Review issue #864: prevent a merge-mode wave boundary from readying or merging an earlier PR when this run pushed no branch, while holding dependents and continuing other work.

Source citations below are relative to `$PDCA_TARGET` (`target/`); evidence and brief citations are relative to this review directory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm HOLD rather than STOP for every unpushed patched member, including red checks, failed texts, and missing records/targets — this intentionally changes failure policy so independent waves continue; brief.md:10, template/src/pdca_harness/flow.py:3513. |
| C2 Reproduction (red pre-fix) | PASS | Independent production-only stash reproduced 10 assertion failures; the green-old-PR case actually readied and merged P, then built E on that rejected head; review-red.log:64, template/tests/test_merge_resume_stranded_prereq.py:2248. |
| C3 Change | PASS | Eligibility is decided before any boundary merge attempt, and the existing hold collector propagates the omission to scheduling and exit status; template/src/pdca_harness/flow.py:3513, template/src/pdca_harness/flow.py:3351, template/src/pdca_harness/flow.py:3617. |
| C4 Verification (red→green) | PASS | Restoring the production hunks changed the same 137-test module from 10 assertion failures to all passing; assertions cover untouched draft P, merged Q, F built after Q, skipped E, and exit codes 3/1; review-green.log:15, template/tests/test_merge_resume_stranded_prereq.py:2218, template/tests/test_merge_resume_stranded_prereq.py:2297. |
| C5 Causal adequacy | PASS | The reproduced cause is attempting a stale publish record without a current push; excluding that attempt removes the cause, with no optional-capability probe or load-time workaround; template/src/pdca_harness/flow.py:3512, template/tests/test_merge_resume_stranded_prereq.py:2257. |
| T1 Structure | PASS | The change reuses deterministic scheduling and hold state, without altering the direct merge API or adding persisted state; template/src/pdca_harness/flow.py:3517, template/src/pdca_harness/merge.py:161. |
| T2 Shape | PASS | Independent docs lint, 70-page render/link audit, six checker tests, 629 relative-link checks, ADR audit, and git diff whitespace check passed; frozen shape/parity logs also report clean output; docs/07-crosscutting.md:969, gate-logs/T2-docs.log:10, gate-logs/host-ci-docs.log:10. |
| T3 Runtime | PASS | Independent driver suite passed 2,955 tests (two skips); frozen evidence additionally records 52 passing root tests, whose local repeat was unavailable because this interpreter lacks Copier; gate-logs/T3-suite.log:83, gate-logs/T3-suite.log:2068, review-root-suite.log:6. |
| T4 Contribution | N/A | Contribution artifacts are intentionally drafted later; the frozen deferred row assigns their substantive audit to the mandatory publish-time rerun; gate-logs/T4-contribution.log:10. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by all five affected file paths across merged history and closed/rejected work — the brief records flow/merge searches, but this synthetic one-commit target has no remotes or PR history to independently settle coverage; brief.md:38, review-grounding.log:4. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether offline evidence suffices for the intended GitHub workflow — gh is installed but every host interaction was stubbed, so actual GitHub behavior and the external integration dependency were not exercised; brief.md:35, template/tests/test_merge_resume_stranded_prereq.py:163, template/tests/test_merge_resume_stranded_prereq.py:276. |

Independent evidence: production hunks alone were stashed, retaining the changed tests, before running `PYTHONPATH=src python3 -m unittest tests.test_merge_resume_stranded_prereq` from `target/template/`. The same command was rerun after `git stash pop`. Full results are in `review-red.log` and `review-green.log`. The restored target diff is byte-for-byte identical to `patch.diff`; no production or test source was edited by this review.

The full driver rerun is captured in `review-suite.log`. Four additional fixture exercises passed (`review-extra.log:5`): an in-batch `Depends on (merged)` edge waits on held P; an empty patch and a missing patch with the proper close marker hold nobody; an unreadable unpushed patch is held safely. The production-import scanner was also rerun; its heuristic only checks newly added test files, so the stronger production-path evidence here is the independent red→green run of the existing module, not that scanner's pass (`gate-logs/C5-prod-path.log:10`).

The local root-suite entry point returned 77: 47 tests counted, three skips, and no Copier-dependent coverage (`review-root-suite.log:3`). This is a review-host limitation, not a patch defect; the frozen root-suite log records all 52 tests passing. Instance-root gate wrappers were not sought in other checkouts. All supplied gate logs are present; contribution deferral is not missing evidence. Only the unfilled integration template is available (`template/docs/INTEGRATION.md.jinja:80`), so no additional project-specific human-only rules can be established from this bundle.

No builder-fixable implementation defect was found. The NEEDS-HUMAN decisions above remain advisory sign-off items.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 864 / merge-wave-holds-unpushed-republish

Both lenses come back clean: I found no correctness bug the patch introduces, and no
NEEDS-HUMAN item. The notes below are minor and for information only.

## Correctness

- `template/src/pdca_harness/flow.py:3513` — the hold test uses `merged.has_patch(d) is False`
  instead of the brief's suggested `integrate._has_patch(d)` (`integrate.py:194`). This is the
  better choice. `merged.has_patch` (`merged.py:228`) never raises and returns `None` for a
  `patch.diff` it cannot read, so such a member is held (fail closed). `integrate._has_patch`
  would have raised inside the wave loop on a bad decode. A close/no-fix member (`False`) still
  reaches `merge_wave`, which skips it as before (`merge.py:771-773`). This matches the Cases.
- `flow.py:3509-3522` — the `pushed` set (`flow.py:3213`) and `published` (`flow.py:3211`) both
  start empty each run, and the real publish path has no "already up to date" early return.
  So a COMPLETE bundle from an earlier run that is listed again is re-published, and if the
  push works it lands in `pushed`. That means the new hold does not wrongly catch healthy
  re-listed bundles. Only a no-target or failed publish ends up held, which is what the brief asks for.
- `flow.py:1663-1680` (`_unpushed_way_out`) — it runs outside `_isolate`, but every call it makes
  is safe here. `publish._resolve_target` → `brief.repo_target` → `brief.field` returns `""`
  for a missing field, and `publish._publish_record` (`publish.py:651-659`) catches
  `ValueError`/`OSError`. The branch order (no target → no PR on record → earlier attempt's PR)
  matches `_merge_way_out` and the brief's wording.
- `flow.py:3516` — the `if d.name not in held_unpushed` guard only stops the line printing twice.
  A member already in the set is still left out of `attempt`, so it can never be readied.
  This is correct.

## Tests

- `template/tests/test_merge_resume_stranded_prereq.py:2223-2229` — in `_boundary_held`, the
  `self.pr["P"]["draft"]` and `_on_main("P")` checks only run when that state exists
  (`if "P" in self.pr`, `if self.fx._has("fix/P")`). In the no-record and no-target tests, those
  two checks are skipped. The proof that nothing was readied or merged then rests on the
  `gh_calls` scan (`:2223-2225`, whose `call[2]`/`call[3]` shape matches the `_gh` stub at `:163-168`)
  and the `events` checks. Those are enough, so this is not a gap, just a note.
- Gate logs agree: C4 shows the bundle test file red with the fix reverted (10 failures) and
  green with it, and T3 passes.

## Reuse / simplification

- `flow.py:3509-3522` and the stack branch at `flow.py:3536-3540` both add a name to
  `held_unpushed` and print one line for it. The two branches use different predicates and
  different wording, so a shared helper would save little. Leaving them as they are is fine.
- `flow.py:3515-3522` — the new stderr line always says "bundles that depend on it or are its
  `Conflicts with` partners are held this run", even when no bundle depends on P. The stack-mode
  line at `flow.py:3540-3542` says the same thing, so the two modes match. Not a defect.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm HOLD rather than STOP for every unpushed patched member, including red checks, failed texts, and missing records/targets — this intentionally changes failure policy so independent waves continue; brief.md:10, template/src/pdca_harness/flow.py:3513.
- [x] T5 Judgment — Confirm prior art by all five affected file paths across merged history and closed/rejected work — the brief records flow/merge searches, but this synthetic one-commit target has no remotes or PR history to independently settle coverage; brief.md:38, review-grounding.log:4.
- [x] Validation — fitness-to-purpose — Decide whether offline evidence suffices for the intended GitHub workflow — gh is installed but every host interaction was stubbed, so actual GitHub behavior and the external integration dependency were not exercised; brief.md:35, template/tests/test_merge_resume_stranded_prereq.py:163, template/tests/test_merge_resume_stranded_prereq.py:276.
- [x] **The mandated way out misleads the operator when the old draft is open, which is this bug's main case.** Brief L10 requires the hold line to say "fix it and `pdca publish <id>`". The code documents why that is not enough. `template/src/pdca_harness/flow.py:1604-1606` says re-publishing "writes a record with no marker, so a human merges either way: the new PR (the old one closed first, since `gh pr create` fails while it is open and the record would then name no PR at all)". `publish.py:425-451` confirms it: a failed create writes `pr_url: ""`. `test_merge_resume_stranded_prereq.py:1514` pins the existing wording, "close it, re-publish (`pdca publish P`)". In the brief's own fixture P has an open draft, so following the line as written erases the PR from the record and the next run has to recover from that. Revise L10 and L25 so the line follows `_merge_way_out`: close the old PR, re-publish, then merge by hand. Test 1 should pin that wording, not only "pushed no branch".
- [x] **The planned tests do not prove "the run goes on", and test 3's setup contradicts the stated driver.** L10 says "in the next wave … a bundle independent of P is built". An independent bundle is never in the next wave: `waves.py:239-245` levels it into wave 0 with P, and "U built" happens before the wave boundary runs (`flow.py:3413` against `flow.py:3470`). So `issue_U` built passes on today's code and on a wrong fix that STOPs instead of holding. Nothing in L34 asserts that a wave-1 bundle is built after a hold.
- [x] **The exit code and the `holds` report are unspecified, though scripts read them.** `cli._results_rc` (`cli.py:707-730`) returns 3 for a run with holds, so a script can "tell that run from a clean one without parsing stderr". Those holds come only from the collector at `flow.py:3566-3570`. L9/L19 point at the `held` path, but the criterion never mentions `holds` or the rc, and every planned test uses `_run` rather than `_cli` (`test_merge_resume_stranded_prereq.py:290` against `:297`).
- [x] **A patched bundle with no usable target falls between "mirror stack mode" and the fail-closed rule.** L9, L12 and L35 cite stack mode's `integrate.unpublished` as the model, but it excludes this bundle: "A patched bundle with no target is neither" (`integrate.py:264`, `_targeted` at `:344-352`). The flow's publish skips it with rc 0 and writes no record (`publish.py:183-188`), so it is never in `pushed`.
- [x] **The dependent's "held" line is not the line the brief assumes, and the `Conflicts with` path prints stack-mode wording.** An in-batch dependent takes the `unmet` branch (`flow.py:878-881`) and prints "flow: {d.name} skipped — prerequisite(s) not ready (P); not built on a base missing them" (`flow.py:952-954`). That line says "skipped", has no way out, and names the prerequisite as written in the brief. The class's `_held_line` helper looks for "flow: issue_E held" and "not merged into main" (`test_merge_resume_stranded_prereq.py:309-319`), so L34's "held with a line naming P" fails if Do reuses that helper. If Do rewrites the line, that is an unlisted change to `_runnable`.
- [x] **The invariant is false as written, and Check is told to test against it.** L12 says "Merge mode readies and merges only PRs this run opened". The pre-wave walk readies and merges PRs that earlier runs opened (`docs/07-crosscutting.md:972-978`, `flow.py:3295`), and L19 keeps it out of scope. The cited sentence at `docs/07-crosscutting.md:969` is about marking, not an "only". `pushed` is not "opened" either: a push whose `gh pr create` failed counts as pushed (`flow.py:649-653`) with no PR opened. Narrow the invariant to the wave boundary: "the wave boundary attempts only a member this run pushed".
- [x] **The brief settles a policy choice the thread left open, and widens it, without flagging it.** The issue says "hold or STOP". L23-25 turn three existing STOPs into a continuing run: red rollup, texts failed, and first-time publish with no record. The first-time case is not a re-publish and has no old head, so it is not the reported defect. `docs/07-crosscutting.md:967` says the mode "fails closed if a PR turns out non-mergeable". After this change an unattended run keeps merging later waves onto the base without P. That may be right, since it matches stack mode, but this is the mode that merges without a human. Name it as a decision for sign-off, not as a mirror of stack mode.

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
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

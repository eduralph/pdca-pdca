# Result — issue 1148 / template-integration-release-candidate-rule

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The integration doc a rendered instance gets has no place for a
  **release-candidate rule** and does not say the branch map goes stale.
  `template/docs/INTEGRATION.md.jinja` §2 (lines 22–26 on `release/0.60`) asks for a per-area
  branch map, an override convention, cross-version cherry-pick rules and a
  master-vs-maintenance rule. It does not ask where a fix for a **candidate** goes while that
  candidate is tested. The guidance for §2, `template/PCDA/quality-cycle/05-repository-integration.md`
  §"2. Branch-target rules" (lines 49–56), has the same gap. Neither says the branch map
  names branches that change at each release (a new candidate branch, a retired maintenance
  branch), so the map has to be updated at every release step. The target's own release model
  has exactly this case. **On `main`** (not on `release/0.60`, whose `README.md` is 226 lines
  and has no candidates), `origin/main:README.md:237-241` says: the first candidate
  `vX.Y.0-rcN` cuts `release/X.Y`, candidate fixes land there, and `main` moves on. The
  self-hosting instance hit it in the 0.60 soak: its §2 named only `release/0.59` while
  `release/0.60` was live.
- Success criterion: With the patch applied, (a) the rendered `docs/INTEGRATION.md` §2 of
  a fresh `copier copy` has two new prompts after `Master-vs-maintenance rule`:
  **`Release-candidate rule:`** (TODO / none — where a fix for a candidate goes, where
  everything else goes meanwhile, how fixes travel between the lines, cite the project's own
  statement) and **`Live lines:`** (TODO — the branches the map names that are live now, and
  the release steps that change them: a release or candidate branch is created, a release
  ships, a maintenance branch is retired; updated through Act, as an act-log entry recorded
  with that release step); and (b) `05-repository-integration.md` §"2. Branch-target rules"
  lists the release-candidate rule beside the master-vs-maintenance rule and says the branch
  map's live lines change at release steps, so it is updated **through Act** at each such
  step (an act-log entry, A6), not only once at integration. §Maintenance (lines 179–185)
  is not edited and (b)'s text agrees with it: the release-step update is an Act update,
  never a mid-cycle edit. The template still renders and the root render suite stays green.
- Repo + branch target: eduralph/pdca-harness @ release/0.60. Release first, then merge
  forward to `main` (not a cherry-pick), per ADR-0020 §4 and INTEGRATION §2, as the issue
  states ("Fix for `v0.60.0-rc1`"; Milestone 0.60.0). The PR to `release/0.60` uses
  `Refs #1148`, not a closing keyword. The issue closes through the forward merge to `main`.
  Both files are byte-identical on `release/0.60` and `main` today, so the forward merge is
  clean.
- Scope (one logical fix) / out of scope: Add the two §2 prompts to `template/docs/INTEGRATION.md.jinja`, using the
  section's existing `- **Label:** TODO …` style. In
  `template/PCDA/quality-cycle/05-repository-integration.md` §"2. Branch-target rules", add
  one bullet for the release-candidate rule beside the master-vs-maintenance bullet, and say
  that the branch map names live lines and is updated at each release step. Word it so it
  agrees with §Maintenance as it stands: the live-lines update goes through Act (an act-log
  entry recorded with the release step), the same route as any integration update; it is
  not a mid-cycle edit. The `Live lines:` prompt is **informational**: it does not answer
  ADR-0020's open item on where the supported-release list lives
  (`docs/design/adr/0020-bug-track.md:382-383`) and adds no `pdca.toml` key. Don't link
  the ADR from the template. /
  out of scope: editing 05 §Maintenance; ADR-0020's [OPEN] supported-release list and any
  `pdca.toml` key for it; the item-2 summary in `docs/01-render-and-integrate.md:94` (already
  partial — it omits master-vs-maintenance — so not a contract); staged `vX.Y.Z` releases on
  `main` (a separate decision; README §Releases does not describe them); any driver change
  (the brief's `Repo + branch target` already carries a release-branch target); the Gramps
  worked-example table in 05 (illustrative, gramps's); this instance's own
  `docs/INTEGRATION.md` (already has both rules); a new render test (the issue's item 3 is
  conditional on a test that already checks §2's fields, and none does: `git grep` of
  `tests/` and `template/tests/` finds no assertion on §2 labels).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — no behavioral production change to revert (test-only or docs-only patch)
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

Review of #1148 for `release/0.60` — add release-candidate routing and Act-maintained live-branch prompts to the rendered integration template and its §2 guidance.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a model-neutral routing rule and ties branch-map updates to release steps under the existing Act policy. `brief.md:20` `template/PCDA/quality-cycle/05-repository-integration.md:181` |
| C2 Reproduction (red pre-fix) | PASS | With only the documentation changes stashed, a fresh Copier render failed both document subtests because each §2 ended at the master-vs-maintenance rule. `tests/test_render_and_run.py:262` |
| C3 Change | NEEDS-HUMAN | Decide whether to expand the approved two-document scope to retain a regression and Markdown parser across three test files — the §2 prose meets the brief and the brief explicitly excluded a new render test. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:94` `tests/test_render_and_run.py:253` |
| C4 Verification (red→green) | PASS | Restoring both documentation changes made the same fresh-render test pass. The configured bundle verifier recorded exit 77 for a docs-only production change. `tests/test_render_and_run.py:265` `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | If retaining the regression, make it catch loss of the release-step update obligation — replacing the guidance's requirement to update the map at each step with a warning that it may go stale still passed, allowing the original staleness problem to recur. `template/PCDA/quality-cycle/05-repository-integration.md:58` `tests/test_render_and_run.py:78` |
| T1 Structure | PASS | An independent Markdown parse put both prompts immediately after the master-vs-maintenance item in each fresh render, and the guidance's Maintenance section matched the base. `template/docs/INTEGRATION.md.jinja:26` `template/PCDA/quality-cycle/05-repository-integration.md:56` `template/PCDA/quality-cycle/05-repository-integration.md:181` |
| T2 Shape | PASS | Local lint, site rendering and the link audit passed, as did the equivalent frozen docs and host CI gates. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:10` `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | Fresh render, Copier availability and prior-release selection checks passed locally. The frozen run passed all 62 root tests, including Copier update, and the 3,928-test driver suite with five skips. `gate-logs/T3-suite.log:40` `gate-logs/T3-suite.log:79` `gate-logs/T3-suite.log:3880` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the publish gate reruns their audit. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | If retaining the regression, require both prompts in the same list as the master-vs-maintenance rule — moving the prompts under a separate “Historical examples” heading passed for both rendered files. `tests/test_render_and_run.py:130` `tests/test_render_and_run.py:170` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the rendered §2 lets a maintainer route candidate and routine fixes, transfer fixes between lines and record branch-map updates through Act at release time — this docs-only change and the quality-cycle guidance require maintainer sign-off on the instructions' usability. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `brief.md:33` |

The frozen production-path scan reports zero added test files. The regression lives in an existing test file, and the re-run exercised the actual Copier render through its class fixture. The disposable target has one base commit and no release tags, so the full Copier update result comes from the frozen suite. `gate-logs/C5-prod-path.log:10` `tests/test_render_and_run.py:204` `gate-logs/T3-suite.log:79`

Prior art was checked by all five changed paths in merged history on `main` and `release/0.60` and against the changed-file lists for all 14 unmerged PRs among 406 closed PRs. None of the 14 touched those paths, and there were zero open PRs. The two documentation files on both branches matched the reviewed base blobs and had neither prompt. `brief.md:99` `template/PCDA/quality-cycle/06-quality-cycle-guidelines.md:96`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1148 (template-integration-release-candidate-rule)

Lens: bugs the patch introduces, plus reuse, simplification and efficiency. Grounded on `$PDCA_TARGET` with the patch applied.

## Findings

- NEEDS-HUMAN [human] — **The added render test goes against the brief's scope.** The brief lists "a new render test" as out of scope, because no existing test checks §2's fields. The patch still adds one: `tests/test_render_and_run.py:253`. It also adds about 150 lines of support code, mostly a hand-written Markdown parser (`_section` `:94`, `_items` `:142`, `_branch_rule_gaps` `:167`, phrase tables `:44-85`). To support it, the patch moves the class into a shared `setUpClass` render (`:190-218`) and changes two other files: `tests/copier_support.py:12-13` and `tests/test_update_compat.py:252`. Rounds 1 and 2 pushed in this direction ("if the test is retained"), but nobody has decided whether to keep it. Keeping it means future 05 and INTEGRATION prose is held to fixed phrases, and the parser is one more surface covered by the rubric's "Hand-written Markdown parsing" class. Dropping it reverts to the brief's accepted docs-only path: C4 exits 77 and the change goes to §6. This is a scope and maintenance call, not a code defect.
- **The test pins wording the patch does not change** (advisory, no tag). `tests/test_render_and_run.py:84` requires 05 §Maintenance to keep `"act-log entries (A6 append-only)"` and `"A1 (no Act mid-cycle)"`. The `LIVE_LINES`/`CANDIDATE_RULE` tables (`:45-59`) pin seven and four exact phrases. A later edit to 05 §Maintenance that changes only wording and keeps the meaning will turn this case red. This is deliberate, per the comment at `:60-64`. If the test is kept, the phrase lists could be cut to one or two key words per required part. That would still catch a missing part with less churn.
- If the test is kept, the parser is correct for the shipped docs and fails closed. Fence open and close match opener character and length (`:114-121`). Comment handling covers comments that open and close on one line and comments that span lines (`:122-129`). The title matches exactly. A missing anchor item gives `at = len(labels)`, so the check reports a gap rather than passing by mistake (`:174-177`). A heading with a closing `#` sequence (`## … ##`) would not match, but that shows up as a red "no list item" failure, never a false green. No defect.

## Correctness checks that came up clean

- Skip and cleanup order: `import_copier()` runs before `mkdtemp` (`tests/test_render_and_run.py:197-201`). `addClassCleanup` also runs when `setUpClass` raises, so a failed render does not leave temp files behind. `tests/run_root_suite.py:61-67` already counts a skip raised in `setUpClass` as not executed, so a copier-less run is still reported as UNVERIFIABLE and never counted as evidence.
- Shared-fixture coupling: `test_branch_rules_…` only reads the render. `test_render_then_slice` runs the generated suite in `out`, which does not touch either doc. Test order does not matter.
- Changed cross-references: `tests/test_update_compat.py:252` cites `test_render_and_run.py:197`, which is the `import_copier()` line. `tests/copier_support.py:12-13` now gives the correct skip location for each suite. No other doc still describes the old skip placement.
- CI runs the new case: `.github/workflows/render-check.yml:44` runs `tests.test_render_and_run`, and `gate-logs/T3-suite.log` shows both cases `ok`.
- The template prose fits the brief. `template/docs/INTEGRATION.md.jinja:27-33` uses the `- **Label:** TODO …` style and puts both items after Master-vs-maintenance. `template/PCDA/quality-cycle/05-repository-integration.md:57-58` sends the live-lines update through Act with an A6 act-log entry. That agrees with §Maintenance, which the patch leaves untouched, and the prose stays neutral on when a release branch is created. The change adds no `pdca.toml` key, so no template config needs to change in step.
- Iteration-2 findings are resolved: the duplicated fixture became one `setUpClass` render. The inaccurate docstring about `rubric.py` was corrected (`:103-105`).

Apart from the scope decision above, the diff is clean on both lenses.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to expand the approved two-document scope to retain a regression and Markdown parser across three test files — the §2 prose meets the brief and the brief explicitly excluded a new render test. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:94` `tests/test_render_and_run.py:253`
- [ ] C5 Causal adequacy — If retaining the regression, make it catch loss of the release-step update obligation — replacing the guidance's requirement to update the map at each step with a warning that it may go stale still passed, allowing the original staleness problem to recur. `template/PCDA/quality-cycle/05-repository-integration.md:58` `tests/test_render_and_run.py:78`
- [ ] T5 Judgment — If retaining the regression, require both prompts in the same list as the master-vs-maintenance rule — moving the prompts under a separate “Historical examples” heading passed for both rendered files. `tests/test_render_and_run.py:130` `tests/test_render_and_run.py:170`
- [ ] Validation — fitness-to-purpose — Confirm the rendered §2 lets a maintainer route candidate and routine fixes, transfer fixes between lines and record branch-map updates through Act at release time — this docs-only change and the quality-cycle guidance require maintainer sign-off on the instructions' usability. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `brief.md:33`
- [ ] **The added render test goes against the brief's scope.** The brief lists "a new render test" as out of scope, because no existing test checks §2's fields. The patch still adds one: `tests/test_render_and_run.py:253`. It also adds about 150 lines of support code, mostly a hand-written Markdown parser (`_section` `:94`, `_items` `:142`, `_branch_rule_gaps` `:167`, phrase tables `:44-85`). To support it, the patch moves the class into a shared `setUpClass` render (`:190-218`) and changes two other files: `tests/copier_support.py:12-13` and `tests/test_update_compat.py:252`. Rounds 1 and 2 pushed in this direction ("if the test is retained"), but nobody has decided whether to keep it. Keeping it means future 05 and INTEGRATION prose is held to fixed phrases, and the parser is one more surface covered by the rubric's "Hand-written Markdown parsing" class. Dropping it reverts to the brief's accepted docs-only path: C4 exits 77 and the change goes to §6. This is a scope and maintenance call, not a code defect.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] **The README citation is from `main`; it isn't on the target branch.** The brief says the release model has this case "(README §Releases, `README.md:237-241`)" and makes it the **Invariant** source ("Source: … the target README §Releases"). It also says "Do must cite path:line on `release/0.60` for every change". On `release/0.60`, `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4, which is on the target. Otherwise Do and Check will look for the quote on `release/0.60` and won't find it.
- [ ] **The way the scope reconciles "Live lines" with §Maintenance isn't in the source.** Scope says a live-lines update "records a release step and lands with that step's change; it is not a mid-cycle rule edit." But `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration "is process-baseline material maintained by Act. Updates land as act-log entries (A6 append-only)." The rendered doc's header says the same (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't silently rewrite)"). Rewriting the branch map at each release step, outside an Act act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without contradicting that file's §Maintenance", can't be met with the brief's wording unless one of two things happens. Either the brief says the release-step update goes through Act (an act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment call the brief has already decided in a way the source doesn't support.
- [ ] **"Live lines" may settle an open ADR question as a side effect.** `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of supported releases lives and who declares one: release branches only become candidates once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today (no match for `supported|release`). A §2 prompt asking for "the branches that are live now" and when they're updated could be taken as that declaration. Then INTEGRATION §2 becomes a second source of truth next to the planned `pdca.toml` list. The brief should say the prompt is informational and does not answer ADR-0020's open item, and it should link to it. Or the human should decide that this issue answers it.
- [ ] **ADR-0020 and the README disagree on when `release/X.Y` is created, and the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`: "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its target and the README for the candidate model. The new 05 guidance ("cutting a candidate" as a release step that updates the branch map) agrees with the README and silently goes past the ADR. This is minor for a prompt that says "cite the project's own statement". Still, the brief should say which source the guidance follows, so Check doesn't flag the 05 text as contradicting the ADR.
- [ ] (minor, scope completeness) **A third list of §2 items is left out.** `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override convention, cross-version cherry-pick rules". The brief lists every touched file and doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a partial summary and not a contract. Leaving it unchanged is defensible, but the brief should list it under out of scope so a reviewer doesn't count it as a missed edit.
- [ ] T5 Judgment — Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133`
- [ ] C3 Change — Decide whether to widen the two-document Plan to retain the new regression test and its Markdown parser — the brief excludes a new render test and the parser adds a maintenance surface. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:108`
- [ ] T5 Judgment — Confirm prior-art clearance for the final three paths — the brief records merged-history and closed-unmerged PR searches for the two documents, and the synthetic target cannot establish whether the added test overlaps upstream or rejected work. `brief.md:99` `tests/test_render_and_run.py:198`
- [ ] Scope: `tests/test_render_and_run.py:172-244` adds `RenderedBranchTargetRules`, a new render test. The brief puts "a new render test" out of scope, because the issue's item 3 only applies if a test already checks §2, and none does. The builder seems to have added it to answer the iteration-1 carry-forward on C4 red→green. It does not change C4: `gate-logs/C4-verify.log:10` still exits 77 (`PDCA-UNVERIFIABLE … test-only or docs-only patch`), so the evidence is still advisory. The test is sound: its helpers find the four pre-fix labels on `HEAD` and the six post-fix labels on the patched tree, so it can fail, and T3 shows it ran and passed (`gate-logs/T3-suite.log:41-42`). A human should decide whether to keep a test the brief scoped out (it adds a §2 render contract) or drop it and keep the slice docs-only, as planned.

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C5 Causal adequacy — If retaining the regression, make it catch loss of the release-step update obligation — replacing the guidance's requirement to update the map at each step with a warning that it may go stale still passed, allowing the original staleness problem to recur. `template/PCDA/quality-cycle/05-repository-integration.md:58` `tests/test_render_and_run.py:78`; T5 Judgment — If retaining the regression, require both prompts in the same list as the master-vs-maintenance rule — moving the prompts under a separate “Historical examples” heading passed for both rendered files. `tests/test_render_and_run.py:130` `tests/test_render_and_run.py:170`. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

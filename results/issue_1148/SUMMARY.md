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
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — patch ships no test (changed: template/PCDA/quality-cycle/05-repository-integration.md template/docs/INTEGRATION.md.jinj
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

Issue #1148 adds release-candidate routing and live-branch maintenance prompts to the rendered integration template and its companion guidance.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines how projects should document candidate routing and release-step upkeep, with a fresh render and the existing Act policy as checks. `brief.md:20` `template/PCDA/quality-cycle/05-repository-integration.md:183` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh Copier render showed zero of the two prompts in each §2 list, reproducing the guidance gap for new instances. `template/docs/INTEGRATION.md.jinja:22` `template/PCDA/quality-cycle/05-repository-integration.md:49` |
| C3 Change | PASS | Both shipped documents cover candidate and ordinary fix destinations, transfer between lines, and the release events that require an Act entry. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` |
| C4 Verification (red→green) | N/A | The per-fix test gate is inapplicable to this prose-only scope and exited 77. An independent Copier rerun went from zero to both prompts in each §2 list after restoring the patch. `gate-logs/C4-verify.log:10` `template/docs/INTEGRATION.md.jinja:27` |
| C5 Causal adequacy | PASS | The two shipped sources now address the omissions that left candidate routing unspecified and the branch map stale, and release-step updates follow the existing Act policy. `template/PCDA/quality-cycle/05-repository-integration.md:57` `template/PCDA/quality-cycle/05-repository-integration.md:183` |
| T1 Structure | PASS | Both rendered §2 lists place the new items immediately after the master-vs-maintenance rule, and the rendered Maintenance section is identical before and after the patch. `template/docs/INTEGRATION.md.jinja:26` `template/PCDA/quality-cycle/05-repository-integration.md:56` |
| T2 Shape | PASS | The docs lint, 76-page site render, link audit, and workflow Markdown and ADR checks passed locally, consistent with the two frozen docs logs. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:10` `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen render, update-compatibility and offline driver suites passed. The local render suite had one host failure, reproduced before and after the patch on a non-root-owned `bwrap` copy, and local update compatibility skipped for lack of release tags. `gate-logs/T3-suite.log:77` `gate-logs/T3-suite.log:95` `gate-logs/T3-suite.log:3880` `template/src/pdca_harness/leaves.py:673` `tests/test_update_compat.py:245` |
| T4 Contribution | N/A | The PR description is drafted after Check, so contribution artifacts are audited by the required publish rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | PASS | The patch stays within the two approved prose sections. Path history and changed-file lists for all 14 closed, unmerged PRs found no competing work, and both pre-fix blobs matched on `main` and `release/0.60` at gate time. `brief.md:99` `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that maintainers can use the rendered prompts to route fixes during candidate testing and keep the branch map current through Act at every release step — those choices determine where fixes land and when the active branch list can be trusted. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:58` |

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1148 (template-integration-release-candidate-rule)

Lenses: correctness bugs the patch introduces, and reuse / simplification / efficiency. Both are judged against the target repo's review rubric. The patch is two prose hunks and touches no code or tests. This follows the iteration-4 sign-off: tests reverted, docs-only.

**Result: no findings on either lens. Nothing NEEDS-HUMAN from this review.**

What I checked, with locations on the patched target:

- **Wording matches the brief.** `template/docs/INTEGRATION.md.jinja:27-33` adds `Release-candidate rule:` (TODO / none) and `Live lines:` (TODO) after `Master-vs-maintenance rule:` (`:26`). They use the same `- **Label:** TODO (…)` shape. The wrapped continuation lines are indented two spaces, which keeps them inside the same list item. The template has no Jinja syntax in the new text, so nothing new can break the render. T3 passed (`gate-logs/T3-suite.log`: 3928 tests OK), and so did host-ci-docs and T2.
- **Agrees with §Maintenance.** `template/PCDA/quality-cycle/05-repository-integration.md:58` sends the live-lines update through Act as an A6 append-only act-log entry, "never a mid-cycle edit". That matches §Maintenance at `:181-187`, which this patch does not edit. "§Maintenance below" points to a real heading below it.
- **Guidance and prompt are consistent.** In the guidance, the candidate rule is conditional ("if the project tests release candidates", `05…md:57`), and the template prompt offers `TODO / none`. Live lines are unconditional in both places (plain `TODO`). The text stays neutral on when a release branch is created ("a release or candidate branch is created"), so it does not contradict ADR-0020 §4.
- **No consumers to update.** No `*.py`, `*.sh` or `*.jinja` file outside the template parses the §2 labels. I searched for `Master-vs-maintenance`, `Per-area branch map` and `Branch-target rules`, so the new labels need no parser or test change. No new `pdca.toml` key is added, so `template/pdca.toml.jinja` does not need to change under the rubric's template-in-step rule. Each file exists only once (`find`), so no other copy has to be kept in sync.
- **Reuse / simplification:** none applies. The patch is prose only and copies the existing prompt shape. The two bullets in `05…md:57-58` are long single lines, but that matches the style of the bullets around them.
- **C4 is UNVERIFIABLE (exit 77).** For a docs-only bundle, the brief and the iteration-4 sign-off record this as the accepted path, judged by reading (INTEGRATION §4). I am not raising it again.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Confirm that maintainers can use the rendered prompts to route fixes during candidate testing and keep the branch map current through Act at every release step — those choices determine where fixes land and when the active branch list can be trusted. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:58`
- [x] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: template/PCDA/quality-cycle/05-repository-integration.md template/docs/INTEGRATION.md.jinj
- [x] **The README citation is from `main`; it isn't on the target branch.** The brief says the release model has this case "(README §Releases, `README.md:237-241`)" and makes it the **Invariant** source ("Source: … the target README §Releases"). It also says "Do must cite path:line on `release/0.60` for every change". On `release/0.60`, `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4, which is on the target. Otherwise Do and Check will look for the quote on `release/0.60` and won't find it.
- [x] **The way the scope reconciles "Live lines" with §Maintenance isn't in the source.** Scope says a live-lines update "records a release step and lands with that step's change; it is not a mid-cycle rule edit." But `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration "is process-baseline material maintained by Act. Updates land as act-log entries (A6 append-only)." The rendered doc's header says the same (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't silently rewrite)"). Rewriting the branch map at each release step, outside an Act act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without contradicting that file's §Maintenance", can't be met with the brief's wording unless one of two things happens. Either the brief says the release-step update goes through Act (an act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment call the brief has already decided in a way the source doesn't support.
- [x] **"Live lines" may settle an open ADR question as a side effect.** `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of supported releases lives and who declares one: release branches only become candidates once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today (no match for `supported|release`). A §2 prompt asking for "the branches that are live now" and when they're updated could be taken as that declaration. Then INTEGRATION §2 becomes a second source of truth next to the planned `pdca.toml` list. The brief should say the prompt is informational and does not answer ADR-0020's open item, and it should link to it. Or the human should decide that this issue answers it.
- [x] **ADR-0020 and the README disagree on when `release/X.Y` is created, and the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`: "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its target and the README for the candidate model. The new 05 guidance ("cutting a candidate" as a release step that updates the branch map) agrees with the README and silently goes past the ADR. This is minor for a prompt that says "cite the project's own statement". Still, the brief should say which source the guidance follows, so Check doesn't flag the 05 text as contradicting the ADR.
- [x] (minor, scope completeness) **A third list of §2 items is left out.** `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override convention, cross-version cherry-pick rules". The brief lists every touched file and doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a partial summary and not a contract. Leaving it unchanged is defensible, but the brief should list it under out of scope so a reviewer doesn't count it as a missed edit.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133`
- [x] C3 Change — Decide whether to widen the two-document Plan to retain the new regression test and its Markdown parser — the brief excludes a new render test and the parser adds a maintenance surface. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:108`
- [x] T5 Judgment — Confirm prior-art clearance for the final three paths — the brief records merged-history and closed-unmerged PR searches for the two documents, and the synthetic target cannot establish whether the added test overlaps upstream or rejected work. `brief.md:99` `tests/test_render_and_run.py:198`
- [x] Scope: `tests/test_render_and_run.py:172-244` adds `RenderedBranchTargetRules`, a new render test. The brief puts "a new render test" out of scope, because the issue's item 3 only applies if a test already checks §2, and none does. The builder seems to have added it to answer the iteration-1 carry-forward on C4 red→green. It does not change C4: `gate-logs/C4-verify.log:10` still exits 77 (`PDCA-UNVERIFIABLE … test-only or docs-only patch`), so the evidence is still advisory. The test is sound: its helpers find the four pre-fix labels on `HEAD` and the six post-fix labels on the patched tree, so it can fail, and T3 shows it ran and passed (`gate-logs/T3-suite.log:41-42`). A human should decide whether to keep a test the brief scoped out (it adds a §2 render contract) or drop it and keep the slice docs-only, as planned.
- [x] C3 Change — Decide whether to expand the approved two-document scope to retain a regression and Markdown parser across three test files — the §2 prose meets the brief and the brief explicitly excluded a new render test. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:94` `tests/test_render_and_run.py:253`
- [x] **The added render test goes against the brief's scope.** The brief lists "a new render test" as out of scope, because no existing test checks §2's fields. The patch still adds one: `tests/test_render_and_run.py:253`. It also adds about 150 lines of support code, mostly a hand-written Markdown parser (`_section` `:94`, `_items` `:142`, `_branch_rule_gaps` `:167`, phrase tables `:44-85`). To support it, the patch moves the class into a shared `setUpClass` render (`:190-218`) and changes two other files: `tests/copier_support.py:12-13` and `tests/test_update_compat.py:252`. Rounds 1 and 2 pushed in this direction ("if the test is retained"), but nobody has decided whether to keep it. Keeping it means future 05 and INTEGRATION prose is held to fixed phrases, and the parser is one more surface covered by the rubric's "Hand-written Markdown parsing" class. Dropping it reverts to the brief's accepted docs-only path: C4 exits 77 and the change goes to §6. This is a scope and maintenance call, not a code defect.

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Issue #1148 adds release-candidate routing and prompts for keeping the live branch map current through Act to the rendered integration template and its guidance.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what each project must supply for candidate and non-candidate routing, transfers between lines, and release-step upkeep while leaving branch timing to the project's release model. `template/docs/INTEGRATION.md.jinja:22` `template/PCDA/quality-cycle/05-repository-integration.md:49` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh Copier render failed both document assertions because both §2 lists ended at the maintenance rule. `tests/test_render_and_run.py:275` |
| C3 Change | NEEDS-HUMAN | Decide whether to retain the new regression and Markdown parser in this slice or return that expansion to Plan — the original scope excludes a new test, and the carry-forward treats retaining it as conditional. `tests/test_render_and_run.py:104` `tests/test_render_and_run.py:261` |
| C4 Verification (red→green) | PASS | Restoring the patch made both fresh-render assertions pass. The formal bundle verifier exited 77 because it found no behavioral production change to revert. `tests/test_render_and_run.py:275` `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | PASS | Both shipped documents now ask for the routing and release-step upkeep that were missing, grounded in the existing Act process. Removing routing details or weakening the upkeep obligation made the regression fail. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `template/PCDA/quality-cycle/05-repository-integration.md:183` |
| T1 Structure | PASS | The two prompts follow the master-vs-maintenance rule in both §2 lists, §Maintenance is intact, and the two render tests share one fixture. `template/docs/INTEGRATION.md.jinja:26` `template/PCDA/quality-cycle/05-repository-integration.md:56` `template/PCDA/quality-cycle/05-repository-integration.md:181` `tests/test_render_and_run.py:202` |
| T2 Shape | PASS | Docs lint, the 76-page site and link audit, and the host workflow's checker tests and scans passed on rerun. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:11` `gate-logs/host-ci-docs.log:11` |
| T3 Runtime | PASS | The frozen root and offline suites passed, including all five release-update cases. Locally the update suite skipped for absent tags, and the generated and offline suites each hit the same Bubblewrap ownership failure reproduced on the base. `gate-logs/T3-suite.log:79` `gate-logs/T3-suite.log:95` `gate-logs/T3-suite.log:3880` |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit reruns at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the regression require an actual §2 list item — prefixing either candidate bullet with `<!-- candidate note -->` still passed, while the repository's Markdown renderer put the candidate text in a top-level HTML block and split the list. `tests/test_render_and_run.py:137` `tests/test_render_and_run.py:275` `docs/publishing/tools/render_site.py:196` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Sign off on both rendered §2 lists as usable release guidance — confirm a team can identify the candidate and regular fix destinations during a soak and knows when to record each branch-map change through Act. The brief reserves the docs-only change and the quality-cycle guidance for human sign-off. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` |

I checked merged history on `main` and `release/0.60` by all five affected file paths and found no prior fix for this issue. None of the 14 closed-unmerged PRs touched those paths, and no open PRs existed when checked. All five current upstream blobs on both branches matched the local pre-fix blobs.

The reviewer sandbox reports UID 65534 for the installed Bubblewrap directory and binary. The unchanged ownership check requires UID 0, and the same failure reproduced with the pre-fix test and driver. `template/src/pdca_harness/leaves.py:673` `template/tests/test_leaf_sandbox_install.py:1299`

The candidate regression also rejected moving either candidate item under a separate “Historical examples” heading. The frozen production-path scan reports no new test file and makes no assertion about this new case in an existing file. `gate-logs/C5-prod-path.log:10`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1148 (template-integration-release-candidate-rule)

Lenses: correctness bugs the patch introduces, and reuse, simplification and efficiency. Cited lines are on the patched target (`$PDCA_TARGET`).

## Findings

- NEEDS-HUMAN [human] — **The test conflicts with the brief's scope, and it pins prose word for word.** The brief lists "a new render test" as **out of scope**. Its stated reason is that no existing test checks §2's labels. The iteration carry-forwards then asked for the test only "if retaining the regression". The patch keeps it, and it compares the whole text of the three §2 items in each rendered document word for word (`tests/test_render_and_run.py:85-113`). It also compares the whole of the unedited 05 §Maintenance (`tests/test_render_and_run.py:118-124`, checked at `:361-364`). Any later rewording of those paragraphs, including §Maintenance, which #1148 deliberately leaves alone, now fails `render-check` until someone edits the test in step. A human needs to decide two things. First, whether a test that fails on any rewording fits this docs-only slice, or whether the slice goes back to the brief's docs-only, C4-77 path. Second, if the test is kept, whether pinning §Maintenance belongs to #1148 at all.
- [impl, P3, not blocking] **A comment cites a line number in another file.** `tests/test_update_compat.py:252` points at `test_render_and_run.py:205`. The patch had to change that number because it moved the code, which shows how easily such a reference goes stale. Naming the place instead ("`RenderAndRun.setUpClass`, `RenderCliName`'s test body") would not break when lines move. This cleanup is optional.
- **Fixture refactor: correct, nothing to fix.** Moving the render into `setUpClass` (`tests/test_render_and_run.py:201-226`) keeps `import_copier()` above `mkdtemp()`. The suite therefore still skips without allocating anything, which `test_copier_availability.BareDeveloperRunIsUnchanged` checks (its pass is in `gate-logs/T3-suite.log`). `addClassCleanup` (`:209`) also removes the temp dir when `setUpClass` fails part-way. The `copier_support.py:12-13` docstring now matches the change. The two cases share `out`, but the branch-rules case only reads files and runs first in alphabetical order, so the generated project's test run in `test_render_then_slice` cannot affect it. This change answers the efficiency finding from round 2: the suite renders once, not twice.
- **Hand-written Markdown parser: no conformance defect found.** `_section` (`tests/test_render_and_run.py:137-184`) matches the title exactly. A fence closes only on its opener's character, in a run at least as long, with nothing after it. Headings inside fences and comments are ignored. Lines it cannot interpret become `None`, which ends a list in `_lists`, so they can only make the check fail, never pass. The docstring no longer claims to match `rubric._section`, which fixes the round-2 finding.
- **Prose changes: correct.** The two new prompts (`template/docs/INTEGRATION.md.jinja:27-33`) use the `- **Label:** TODO …` style of `:26`. The 05 bullets (`template/PCDA/quality-cycle/05-repository-integration.md:57-58`) agree with §Maintenance (`:181-187`): the update goes through Act as an act-log entry, A6 append-only, never a mid-cycle edit. They do not say when a release branch is created. The patch adds no `pdca.toml` key, so the template-in-step rule does not apply. T2 and host-CI docs checks pass.

Apart from the scope question above, I found no correctness bugs and no reuse or efficiency problems in this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to retain the new regression and Markdown parser in this slice or return that expansion to Plan — the original scope excludes a new test, and the carry-forward treats retaining it as conditional. `tests/test_render_and_run.py:104` `tests/test_render_and_run.py:261`
- [ ] T5 Judgment — Make the regression require an actual §2 list item — prefixing either candidate bullet with `<!-- candidate note -->` still passed, while the repository's Markdown renderer put the candidate text in a top-level HTML block and split the list. `tests/test_render_and_run.py:137` `tests/test_render_and_run.py:275` `docs/publishing/tools/render_site.py:196`
- [ ] Validation — fitness-to-purpose — Sign off on both rendered §2 lists as usable release guidance — confirm a team can identify the candidate and regular fix destinations during a soak and knows when to record each branch-map change through Act. The brief reserves the docs-only change and the quality-cycle guidance for human sign-off. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57`
- [ ] **The test conflicts with the brief's scope, and it pins prose word for word.** The brief lists "a new render test" as **out of scope**. Its stated reason is that no existing test checks §2's labels. The iteration carry-forwards then asked for the test only "if retaining the regression". The patch keeps it, and it compares the whole text of the three §2 items in each rendered document word for word (`tests/test_render_and_run.py:85-113`). It also compares the whole of the unedited 05 §Maintenance (`tests/test_render_and_run.py:118-124`, checked at `:361-364`). Any later rewording of those paragraphs, including §Maintenance, which #1148 deliberately leaves alone, now fails `render-check` until someone edits the test in step. A human needs to decide two things. First, whether a test that fails on any rewording fits this docs-only slice, or whether the slice goes back to the brief's docs-only, C4-77 path. Second, if the test is kept, whether pinning §Maintenance belongs to #1148 at all.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] **The README citation is from `main`; it isn't on the target branch.** The brief says the release model has this case "(README §Releases, `README.md:237-241`)" and makes it the **Invariant** source ("Source: … the target README §Releases"). It also says "Do must cite path:line on `release/0.60` for every change". On `release/0.60`, `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4, which is on the target. Otherwise Do and Check will look for the quote on `release/0.60` and won't find it.
- [ ] **The way the scope reconciles "Live lines" with §Maintenance isn't in the source.** Scope says a live-lines update "records a release step and lands with that step's change; it is not a mid-cycle rule edit." But `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration "is process-baseline material maintained by Act. Updates land as act-log entries (A6 append-only)." The rendered doc's header says the same (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't silently rewrite)"). Rewriting the branch map at each release step, outside an Act act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without contradicting that file's §Maintenance", can't be met with the brief's wording unless one of two things happens. Either the brief says the release-step update goes through Act (an act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment call the brief has already decided in a way the source doesn't support.
- [ ] **"Live lines" may settle an open ADR question as a side effect.** `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of supported releases lives and who declares one: release branches only become candidates once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today (no match for `supported|release`). A §2 prompt asking for "the branches that are live now" and when they're updated could be taken as that declaration. Then INTEGRATION §2 becomes a second source of truth next to the planned `pdca.toml` list. The brief should say the prompt is informational and does not answer ADR-0020's open item, and it should link to it. Or the human should decide that this issue answers it.
- [ ] **ADR-0020 and the README disagree on when `release/X.Y` is created, and the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`: "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its target and the README for the candidate model. The new 05 guidance ("cutting a candidate" as a release step that updates the branch map) agrees with the README and silently goes past the ADR. This is minor for a prompt that says "cite the project's own statement". Still, the brief should say which source the guidance follows, so Check doesn't flag the 05 text as contradicting the ADR.
- [ ] (minor, scope completeness) **A third list of §2 items is left out.** `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override convention, cross-version cherry-pick rules". The brief lists every touched file and doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a partial summary and not a contract. Leaving it unchanged is defensible, but the brief should list it under out of scope so a reviewer doesn't count it as a missed edit.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133`
- [ ] C3 Change — Decide whether to widen the two-document Plan to retain the new regression test and its Markdown parser — the brief excludes a new render test and the parser adds a maintenance surface. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:108`
- [ ] T5 Judgment — Confirm prior-art clearance for the final three paths — the brief records merged-history and closed-unmerged PR searches for the two documents, and the synthetic target cannot establish whether the added test overlaps upstream or rejected work. `brief.md:99` `tests/test_render_and_run.py:198`
- [ ] Scope: `tests/test_render_and_run.py:172-244` adds `RenderedBranchTargetRules`, a new render test. The brief puts "a new render test" out of scope, because the issue's item 3 only applies if a test already checks §2, and none does. The builder seems to have added it to answer the iteration-1 carry-forward on C4 red→green. It does not change C4: `gate-logs/C4-verify.log:10` still exits 77 (`PDCA-UNVERIFIABLE … test-only or docs-only patch`), so the evidence is still advisory. The test is sound: its helpers find the four pre-fix labels on `HEAD` and the six post-fix labels on the patched tree, so it can fail, and T3 shows it ran and passed (`gate-logs/T3-suite.log:41-42`). A human should decide whether to keep a test the brief scoped out (it adds a §2 render contract) or drop it and keep the slice docs-only, as planned.
- [ ] C3 Change — Decide whether to expand the approved two-document scope to retain a regression and Markdown parser across three test files — the §2 prose meets the brief and the brief explicitly excluded a new render test. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:94` `tests/test_render_and_run.py:253`
- [ ] **The added render test goes against the brief's scope.** The brief lists "a new render test" as out of scope, because no existing test checks §2's fields. The patch still adds one: `tests/test_render_and_run.py:253`. It also adds about 150 lines of support code, mostly a hand-written Markdown parser (`_section` `:94`, `_items` `:142`, `_branch_rule_gaps` `:167`, phrase tables `:44-85`). To support it, the patch moves the class into a shared `setUpClass` render (`:190-218`) and changes two other files: `tests/copier_support.py:12-13` and `tests/test_update_compat.py:252`. Rounds 1 and 2 pushed in this direction ("if the test is retained"), but nobody has decided whether to keep it. Keeping it means future 05 and INTEGRATION prose is held to fixed phrases, and the parser is one more surface covered by the rubric's "Hand-written Markdown parsing" class. Dropping it reverts to the brief's accepted docs-only path: C4 exits 77 and the change goes to §6. This is a scope and maintenance call, not a code defect.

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
- Iteration delta (if iterating): Drop the render test. The brief puts "a new render test" out of scope and sets "Test file: none"; rounds 2-4 were spent hardening a test the round-1 auto-iterate pulled in, not the fix. - Revert ALL changes under tests/ (tests/test_render_and_run.py, tests/copier_support.py, tests/test_update_compat.py): no parser, no setUpClass refactor, no §2 / §Maintenance wording pins. - Ship ONLY the two doc hunks, keeping this round's wording as is: template/docs/INTEGRATION.md.jinja (Release-candidate rule + Live lines prompts) and template/PCDA/quality-cycle/05-repository-integration.md §2 (the two bullets). The human judged that prose fit for purpose. - C4 exit 77 (PDCA-UNVERIFIABLE, docs-only) is the accepted path, judged by reading per INTEGRATION §4. Do not add any test to make C4 go red/green.
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

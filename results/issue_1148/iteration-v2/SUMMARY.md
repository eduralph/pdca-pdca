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

Issue #1148 adds release-candidate routing and live-branch maintenance prompts to the rendered integration template and its §2 guidance.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria give instance maintainers a concrete routing question and a release-step refresh obligation while leaving branch creation timing to each project. `brief.md:20` `brief.md:46` |
| C2 Reproduction (red pre-fix) | PASS | The same fresh Copier render failed both §2 subtests with the two prose edits stashed. The two expected items were absent from each section. `tests/test_render_and_run.py:220` `tests/test_render_and_run.py:232` |
| C3 Change | NEEDS-HUMAN | Decide whether to widen the two-document Plan to retain the new regression test and its Markdown parser — the brief excludes a new render test and the parser adds a maintenance surface. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:108` |
| C4 Verification (red→green) | PASS | The Copier regression ran once per leg and went from two missing-item assertions to green when the docs were restored. The deterministic C4 returned `77` for the non-behavioral paths and records the bundle as `unverifiable`. `tests/test_render_and_run.py:198` `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the regression catch loss of candidate routing and live-branch details if the test is retained — both omissions are addressed in the shipped prose, yet removing those details from both rendered documents left the test green. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `tests/test_render_and_run.py:225` `tests/test_render_and_run.py:237` |
| T1 Structure | PASS | Both §2 lists keep the existing rule order and place the candidate guidance beside the maintenance rule. The release-step instruction agrees with the Act governance in §Maintenance. `template/docs/INTEGRATION.md.jinja:22` `template/PCDA/quality-cycle/05-repository-integration.md:56` `template/PCDA/quality-cycle/05-repository-integration.md:181` |
| T2 Shape | PASS | The local docs lint, 76-page site render, link audit, and host workflow checkers passed, consistent with both frozen docs logs. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:10` `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed the 62-case root suite, including five update cases, and the 3,928-case driver suite. Locally the new render test passed, update coverage required release tags, and both full-suite reruns hit the same baseline host ownership failure. `gate-logs/T3-suite.log:79` `gate-logs/T3-suite.log:95` `gate-logs/T3-suite.log:3880` `template/tests/test_leaf_sandbox_install.py:1299` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred its substantive audit to publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art clearance for the final three paths — the brief records merged-history and closed-unmerged PR searches for the two documents, and the synthetic target cannot establish whether the added test overlaps upstream or rejected work. `brief.md:99` `tests/test_render_and_run.py:198` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the rendered prompts give instance maintainers enough information to route fixes during candidate testing and keep the branch map current through Act at release steps — the brief reserves docs-only and quality-cycle guidance judgments for sign-off. `brief.md:33` `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:58` |

I ran `python -m unittest -v tests.test_render_and_run.RenderedBranchTargetRules` using the installed Copier interpreter. With only the documentation edits stashed, the test ran once and exited `1`. After restoring the docs, it ran once and exited `0`. The restored working diff matched `patch.diff` byte for byte.

For the coverage check, I substituted strings in memory after the real render. I kept the labels, TODOs, source-citation request, and Act keywords while dropping where candidate and other fixes go, how fixes cross lines, and which live branches and release events the map must track. The test still reported `Ran 1 test` and `OK`. The frozen production-path scan reported that its new-file check had nothing to assert because the regression lives in an existing test file. `tests/test_render_and_run.py:220` `gate-logs/C5-prod-path.log:10`

The local root and offline suites each failed the installed Bubblewrap check. The case also failed on its own against the pre-fix snapshot. The installer copy and its directory appeared as UID `65534` locally, while the trust rule requires UID `0`. The one-commit snapshot lacks release tags, so the local update cases skipped and the T3 update result comes from the frozen run. `template/src/pdca_harness/leaves.py:688` `template/tests/test_leaf_sandbox_install.py:1293` `tests/test_update_compat.py:244` `gate-logs/T3-suite.log:79`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1148 (template-integration-release-candidate-rule)

I reviewed the patch for correctness and for reuse and efficiency. The two docs edits have no defects. Both new findings are in the render test that this round added.

## Docs change (the brief's scope): clean

- `template/docs/INTEGRATION.md.jinja:27-28`: both prompts sit right after `Master-vs-maintenance rule` and follow the section's `- **Label:** TODO …` style. `Release-candidate rule` is `TODO / none` and asks the instance to cite its own statement. `Live lines` names the release steps and the Act route. No `pdca.toml` key was added and no ADR is linked, as the brief asks.
- `template/PCDA/quality-cycle/05-repository-integration.md:57-58`: the new bullets sit beside the master-vs-maintenance rule. They send the update through Act ("act-log entry (A6 append-only) … never a mid-cycle edit"), which matches §Maintenance as it stands (`:181-185`, not edited). They also stay neutral on when a release branch is created ("a release or candidate branch is created"), so the wording does not contradict ADR-0020 §4.

## Findings

- NEEDS-HUMAN [human] — Scope: `tests/test_render_and_run.py:172-244` adds `RenderedBranchTargetRules`, a new render test. The brief puts "a new render test" out of scope, because the issue's item 3 only applies if a test already checks §2, and none does. The builder seems to have added it to answer the iteration-1 carry-forward on C4 red→green. It does not change C4: `gate-logs/C4-verify.log:10` still exits 77 (`PDCA-UNVERIFIABLE … test-only or docs-only patch`), so the evidence is still advisory. The test is sound: its helpers find the four pre-fix labels on `HEAD` and the six post-fix labels on the patched tree, so it can fail, and T3 shows it ran and passed (`gate-logs/T3-suite.log:41-42`). A human should decide whether to keep a test the brief scoped out (it adds a §2 render contract) or drop it and keep the slice docs-only, as planned.
- NEEDS-HUMAN [impl] — Efficiency: `tests/test_render_and_run.py:200-218` repeats the whole fixture from `test_render_then_slice` (`:41-60`): copying the repo tree, `git init`, adding, committing, tagging and running `copier.run_copy`. That doubles the most expensive setup in a suite that already takes about 364 s (`check-gates.json` T3 `duration_secs`). The two §2 assertions only read files from the render. Either fold them into `test_render_then_slice` as a `subTest`, or render once in a shared `setUpClass` and use it in both cases. The 14-line fixture is also pasted almost verbatim, which a shared helper would remove.
- NEEDS-HUMAN [impl] — Inaccurate docstring that also duplicates an existing parser: `tests/test_render_and_run.py:115-116` says the new `_section` follows "the rules `template/src/pdca_harness/rubric.py` reads a section by". They differ. `rubric.py:51-58,92` matches a heading after lowercasing and also as a prefix (`title.startswith(wanted)`), while the test matches the exact title. `rubric.py:64-71` treats a line that opens and closes a comment on the same line as visible and skips the whole line that opens a comment, while the test uses last-`<!--`-vs-last-`-->` logic. Matching the exact title is the right choice here: the rubric says section names match exactly or as a documented prefix. So the fix is to correct the docstring, for example "the same fence and comment rules, with an exact title match", instead of claiming the two parsers agree. The test cannot reuse `rubric._section` as it stands, because prefix matching would let a `… (old)` heading stand in, which the comment at `:96-98` explicitly rules out.

No other correctness issues. The test's fence handling closes a fence only on the same character, at least as long as the opener, with nothing after it. It ignores headings inside fences and comments, and the `_items` continuation join is correct for the two documents it reads.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to widen the two-document Plan to retain the new regression test and its Markdown parser — the brief excludes a new render test and the parser adds a maintenance surface. `brief.md:63` `brief.md:80` `tests/test_render_and_run.py:108`
- [ ] C5 Causal adequacy — Make the regression catch loss of candidate routing and live-branch details if the test is retained — both omissions are addressed in the shipped prose, yet removing those details from both rendered documents left the test green. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `tests/test_render_and_run.py:225` `tests/test_render_and_run.py:237`
- [ ] T5 Judgment — Confirm prior-art clearance for the final three paths — the brief records merged-history and closed-unmerged PR searches for the two documents, and the synthetic target cannot establish whether the added test overlaps upstream or rejected work. `brief.md:99` `tests/test_render_and_run.py:198`
- [ ] Validation — fitness-to-purpose — Decide whether the rendered prompts give instance maintainers enough information to route fixes during candidate testing and keep the branch map current through Act at release steps — the brief reserves docs-only and quality-cycle guidance judgments for sign-off. `brief.md:33` `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:58`
- [ ] Scope: `tests/test_render_and_run.py:172-244` adds `RenderedBranchTargetRules`, a new render test. The brief puts "a new render test" out of scope, because the issue's item 3 only applies if a test already checks §2, and none does. The builder seems to have added it to answer the iteration-1 carry-forward on C4 red→green. It does not change C4: `gate-logs/C4-verify.log:10` still exits 77 (`PDCA-UNVERIFIABLE … test-only or docs-only patch`), so the evidence is still advisory. The test is sound: its helpers find the four pre-fix labels on `HEAD` and the six post-fix labels on the patched tree, so it can fail, and T3 shows it ran and passed (`gate-logs/T3-suite.log:41-42`). A human should decide whether to keep a test the brief scoped out (it adds a §2 render contract) or drop it and keep the slice docs-only, as planned.
- [ ] Efficiency: `tests/test_render_and_run.py:200-218` repeats the whole fixture from `test_render_then_slice` (`:41-60`): copying the repo tree, `git init`, adding, committing, tagging and running `copier.run_copy`. That doubles the most expensive setup in a suite that already takes about 364 s (`check-gates.json` T3 `duration_secs`). The two §2 assertions only read files from the render. Either fold them into `test_render_then_slice` as a `subTest`, or render once in a shared `setUpClass` and use it in both cases. The 14-line fixture is also pasted almost verbatim, which a shared helper would remove.
- [ ] Inaccurate docstring that also duplicates an existing parser: `tests/test_render_and_run.py:115-116` says the new `_section` follows "the rules `template/src/pdca_harness/rubric.py` reads a section by". They differ. `rubric.py:51-58,92` matches a heading after lowercasing and also as a prefix (`title.startswith(wanted)`), while the test matches the exact title. `rubric.py:64-71` treats a line that opens and closes a comment on the same line as visible and skips the whole line that opens a comment, while the test uses last-`<!--`-vs-last-`-->` logic. Matching the exact title is the right choice here: the rubric says section names match exactly or as a documented prefix. So the fix is to correct the docstring, for example "the same fence and comment rules, with an exact title match", instead of claiming the two parsers agree. The test cannot reuse `rubric._section` as it stands, because prefix matching would let a `… (old)` heading stand in, which the comment at `:96-98` explicitly rules out.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] **The README citation is from `main`; it isn't on the target branch.** The brief says the release model has this case "(README §Releases, `README.md:237-241`)" and makes it the **Invariant** source ("Source: … the target README §Releases"). It also says "Do must cite path:line on `release/0.60` for every change". On `release/0.60`, `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4, which is on the target. Otherwise Do and Check will look for the quote on `release/0.60` and won't find it.
- [ ] **The way the scope reconciles "Live lines" with §Maintenance isn't in the source.** Scope says a live-lines update "records a release step and lands with that step's change; it is not a mid-cycle rule edit." But `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration "is process-baseline material maintained by Act. Updates land as act-log entries (A6 append-only)." The rendered doc's header says the same (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't silently rewrite)"). Rewriting the branch map at each release step, outside an Act act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without contradicting that file's §Maintenance", can't be met with the brief's wording unless one of two things happens. Either the brief says the release-step update goes through Act (an act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment call the brief has already decided in a way the source doesn't support.
- [ ] **"Live lines" may settle an open ADR question as a side effect.** `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of supported releases lives and who declares one: release branches only become candidates once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today (no match for `supported|release`). A §2 prompt asking for "the branches that are live now" and when they're updated could be taken as that declaration. Then INTEGRATION §2 becomes a second source of truth next to the planned `pdca.toml` list. The brief should say the prompt is informational and does not answer ADR-0020's open item, and it should link to it. Or the human should decide that this issue answers it.
- [ ] **ADR-0020 and the README disagree on when `release/X.Y` is created, and the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`: "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its target and the README for the candidate model. The new 05 guidance ("cutting a candidate" as a release step that updates the branch map) agrees with the README and silently goes past the ADR. This is minor for a prompt that says "cite the project's own statement". Still, the brief should say which source the guidance follows, so Check doesn't flag the 05 text as contradicting the ADR.
- [ ] (minor, scope completeness) **A third list of §2 items is left out.** `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override convention, cross-version cherry-pick rules". The brief lists every touched file and doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a partial summary and not a contract. Leaving it unchanged is defensible, but the brief should list it under out of scope so a reviewer doesn't count it as a missed edit.
- [ ] T5 Judgment — Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133`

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the regression catch loss of candidate routing and live-branch details if the test is retained — both omissions are addressed in the shipped prose, yet removing those details from both rendered documents left the test green. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` `tests/test_render_and_run.py:225` `tests/test_render_and_run.py:237`; Efficiency: `tests/test_render_and_run.py:200-218` repeats the whole fixture from `test_render_then_slice` (`:41-60`): copying the repo tree, `git init`, adding, committing, tagging and running `copier.run_copy`. That doubles the most expensive setup in a suite that already takes about 364 s (`check-gates.json` T3 `duration_secs`). The two §2 assertions only read files from the render. Either fold them into `test_render_then_slice` as a `subTest`, or render once in a shared `setUpClass` and use it in both cases. The 14-line fixture is also pasted almost verbatim, which a shared helper would remove.; Inaccurate docstring that also duplicates an existing parser: `tests/test_render_and_run.py:115-116` says the new `_section` follows "the rules `template/src/pdca_harness/rubric.py` reads a section by". They differ. `rubric.py:51-58,92` matches a heading after lowercasing and also as a prefix (`title.startswith(wanted)`), while the test matches the exact title. `rubric.py:64-71` treats a line that opens and closes a comment on the same line as visible and skips the whole line that opens a comment, while the test uses last-`<!--`-vs-last-`-->` logic. Matching the exact title is the right choice here: the rubric says section names match exactly or as a documented prefix. So the fix is to correct the docstring, for example "the same fence and comment rules, with an exact title match", instead of claiming the two parsers agree. The test cannot reuse `rubric._section` as it stands, because prefix matching would let a `… (old)` heading stand in, which the comment at `:96-98` explicitly rules out.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

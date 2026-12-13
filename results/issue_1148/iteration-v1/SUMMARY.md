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

Issue #1148 addresses missing release-candidate routing and live-branch maintenance guidance in rendered integrations.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | A fresh render can establish the prompt contract, and the release-step rule is defined for projects with different release schedules. `template/docs/INTEGRATION.md.jinja:22` `brief.md:19` |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, a fresh Copier render produced §2 and the search for the two prompts returned exit 1 with zero matches. `template/docs/INTEGRATION.md.jinja:22` |
| C3 Change | PASS | After stash pop, both prompts rendered directly after the maintenance rule, and the paired guidance leaves branch-creation timing to each project. `template/docs/INTEGRATION.md.jinja:26` `template/PCDA/quality-cycle/05-repository-integration.md:57` |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the rendered-text red→green suffices for docs-only sign-off — both prompts appeared after restoring the patch, and the bundle verifier exited 77 because there is no per-fix test. `template/docs/INTEGRATION.md.jinja:27` `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | PASS | The shipped template addresses the original routing gap at instance creation, and the release-step Act record gives maintainers a way to keep the branch map current. The production-path scanner had no new tests to inspect. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:58` `gate-logs/C5-prod-path.log:10` |
| T1 Structure | PASS | Both prompts sit in the existing §2 branch-target lists, and the guidance points to the established Act maintenance procedure. `template/docs/INTEGRATION.md.jinja:22` `template/PCDA/quality-cycle/05-repository-integration.md:49` `template/PCDA/quality-cycle/05-repository-integration.md:183` |
| T2 Shape | PASS | The local docs lint, 76-page site link audit, and host workflow checker steps passed. Both frozen docs logs also show clean lint and link audits. `.github/workflows/docs-check.yml:40` `gate-logs/T2-docs.log:11` `gate-logs/host-ci-docs.log:11` |
| T3 Runtime | PASS | The frozen run passed the root and driver suites, including all five prior-release update cases. The local suite reruns hit the same `bwrap` trust failure reproduced in both the pre-fix and patched renders, and the tagless local snapshot skipped the prior-release update. `gate-logs/T3-suite.log:77` `gate-logs/T3-suite.log:93` `gate-logs/T3-suite.log:3878` `template/tests/test_leaf_sandbox_install.py:1299` `tests/test_update_compat.py:245` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, so the deferred audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Walk the 0.60 candidate scenario using the rendered prompts and confirm that a maintainer can place candidate and unrelated fixes, identify the forward-merge route, and know when a live-branch change needs an Act entry. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57` |

The local T3 failure was the sole failing case in each local suite. The installed `bwrap` and its directory appeared under UID 65534, while the trust check requires UID 0. The independent pre-fix and patched Copier renders both succeeded, and both reproduced that same sandbox-test failure when it was run directly. `template/src/pdca_harness/leaves.py:688` `template/tests/test_leaf_sandbox_install.py:1299`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1148 / template-integration-release-candidate-rule

Lenses: correctness bugs the patch introduces; reuse, simplification and efficiency. The patch adds only prose: two bullets in each of two template files. I checked it against the target tree at `$PDCA_TARGET` (pre-fix base 6f498aa with the patch applied).

**Result: the diff is clean on both lenses. I found nothing that needs a human decision.**

What I checked:

- `template/docs/INTEGRATION.md.jinja:27-28`: neither new line contains Jinja syntax (`{{`, `{%`, `{#`), so rendering cannot break here. Both lines use the section's existing `- **Label:** TODO …` style from `:26`, and both sit right after the master-vs-maintenance prompt, as the brief requires. `Release-candidate rule` uses `TODO / none`, which matches the guidance's "if the project tests release candidates" condition at `05-repository-integration.md:57`. `Live lines` uses plain `TODO`, which matches the unconditional guidance bullet at `:58`. The gate logs show T3 passing (render + update-compat, `Ran 3928 tests … OK`) and T2 plus host-CI docs passing.
- `template/PCDA/quality-cycle/05-repository-integration.md:57-58`: the new bullets match the parenthetical "(cite the project's own statement of it)" wording at `:56`. The live-lines bullet sends the update through Act ("an act-log entry … never a mid-cycle edit"). That agrees with the §Maintenance text the patch leaves untouched at `:181-186` (act-log entries, A1 no Act mid-cycle). The wording stays neutral on when a release branch is created ("a release or candidate branch is created"), so it does not conflict with ADR-0020 §4. The cross-reference style `§Maintenance` matches the existing `§Precondition` at `:183`.
- Template and rendered output stay in step (rubric MUST): neither file has a mirrored or rendered copy anywhere else in the repo. `git ls-files` lists only these two paths, and `Master-vs-maintenance` appears only in the template. The patch adds no config key, so `template/pdca.toml.jinja` does not need to change.
- Reuse and simplification: nothing applies. The prose does not duplicate any existing bullet and adds no code.
- Rubric defect classes (partial state, persistence order, locks, Markdown parsing, workflow paths, tests CI does not run): the diff touches none of these surfaces. The patch ships no test, which is the brief's accepted path for a docs-only slice (C4 exited 77, unverifiable, and goes to §6 by design). I am not raising that as a finding.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Decide whether the rendered-text red→green suffices for docs-only sign-off — both prompts appeared after restoring the patch, and the bundle verifier exited 77 because there is no per-fix test. `template/docs/INTEGRATION.md.jinja:27` `gate-logs/C4-verify.log:10`
- [ ] T5 Judgment — Confirm the reported merged-history and closed/rejected PR searches for both changed paths before publishing — the disposable target returned only its synthetic base commit for those paths and has no PR corpus, so duplication or prior rejection remains independently unresolved. `brief.md:99` `template/docs/fork-discipline.md.jinja:133`
- [ ] Validation — fitness-to-purpose — Walk the 0.60 candidate scenario using the rendered prompts and confirm that a maintainer can place candidate and unrelated fixes, identify the forward-merge route, and know when a live-branch change needs an Act entry. `template/docs/INTEGRATION.md.jinja:27` `template/PCDA/quality-cycle/05-repository-integration.md:57`
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: template/PCDA/quality-cycle/05-repository-integration.md template/docs/INTEGRATION.md.jinj
- [ ] **The README citation is from `main`; it isn't on the target branch.** The brief says the release model has this case "(README §Releases, `README.md:237-241`)" and makes it the **Invariant** source ("Source: … the target README §Releases"). It also says "Do must cite path:line on `release/0.60` for every change". On `release/0.60`, `README.md` has only 226 lines. Its §Releases (`README.md:196-208`) has no release candidates: `git grep -i -E 'rc[0-9N]|candidate' origin/release/0.60 -- README.md` finds nothing. The text the brief quotes is `origin/main:README.md:237-241`. The planner should cite `origin/main:README.md:237-241` explicitly, or ground the invariant on ADR-0020 §4, which is on the target. Otherwise Do and Check will look for the quote on `release/0.60` and won't find it.
- [ ] **The way the scope reconciles "Live lines" with §Maintenance isn't in the source.** Scope says a live-lines update "records a release step and lands with that step's change; it is not a mid-cycle rule edit." But `template/PCDA/quality-cycle/05-repository-integration.md:181-185` says the integration "is process-baseline material maintained by Act. Updates land as act-log entries (A6 append-only)." The rendered doc's header says the same (`template/docs/INTEGRATION.md.jinja:11`: "Maintained by Act (append changes; don't silently rewrite)"). Rewriting the branch map at each release step, outside an Act act-log entry, is the kind of edit §Maintenance rules out. Criterion (b), "without contradicting that file's §Maintenance", can't be met with the brief's wording unless one of two things happens. Either the brief says the release-step update goes through Act (an act-log entry), or the patch also changes §Maintenance. Changing §Maintenance would be a second, unscoped edit. Choose one in the brief. As written, criterion (b) is a judgment call the brief has already decided in a way the source doesn't support.
- [ ] **"Live lines" may settle an open ADR question as a side effect.** `docs/design/adr/0020-bug-track.md:382-383` lists as **[OPEN]**: "Where the list of supported releases lives and who declares one: release branches only become candidates once an instance declares them". ADR-0020 §4 (`:130-131`) says the supported release branches are declared "in `pdca.toml`". `template/pdca.toml.jinja` has no such key today (no match for `supported|release`). A §2 prompt asking for "the branches that are live now" and when they're updated could be taken as that declaration. Then INTEGRATION §2 becomes a second source of truth next to the planned `pdca.toml` list. The brief should say the prompt is informational and does not answer ADR-0020's open item, and it should link to it. Or the human should decide that this issue answers it.
- [ ] **ADR-0020 and the README disagree on when `release/X.Y` is created, and the brief leans on both.** ADR-0020 §4 (`0020-bug-track.md:130-131`): a release branch is "created when that release ships, not when its milestone opens". `origin/main:README.md:238`: "The first candidate cuts `release/X.Y` from `main`". The brief cites ADR-0020 §4 for its target and the README for the candidate model. The new 05 guidance ("cutting a candidate" as a release step that updates the branch map) agrees with the README and silently goes past the ADR. This is minor for a prompt that says "cite the project's own statement". Still, the brief should say which source the guidance follows, so Check doesn't flag the 05 text as contradicting the ADR.
- [ ] (minor, scope completeness) **A third list of §2 items is left out.** `docs/01-render-and-integrate.md:94` summarizes item 2 as "per-area branch map, override convention, cross-version cherry-pick rules". The brief lists every touched file and doesn't mention this one. This line already leaves out master-vs-maintenance, so it's a partial summary and not a contract. Leaving it unchanged is defensible, but the brief should list it under out of scope so a reviewer doesn't count it as a missed edit.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the rendered-text red→green suffices for docs-only sign-off — both prompts appeared after restoring the patch, and the bundle verifier exited 77 because there is no per-fix test. `template/docs/INTEGRATION.md.jinja:27` `gate-logs/C4-verify.log:10`. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

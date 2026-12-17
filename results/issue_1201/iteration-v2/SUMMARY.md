# Result — issue 1201 / installable-package-proposal-instance

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: a draft enhancement proposal,
  `docs/design/proposals/draft/0010-installable-package-instance.md`. It settles #1118's
  instance-side items under 0009's decision:
  - 1: extension points instead of forks;
  - 2: the files that live in the instance, `pdca init`/`pdca sync` and the `doctor`
    drift check, including parameterization without Jinja;
  - 3: `pdca.toml` schema migration;
  - 6: migration of existing rendered instances.

  The maintainer can then accept, rescope or withdraw it together with 0009.
- Success criterion: 
  1. **The file.** `docs/design/proposals/draft/0010-installable-package-instance.md`
     exists (see Numbering). It is built from `docs/design/templates/proposal.md` and has
     this frontmatter:
     - `type: proposal`
     - `status: draft`
     - `author: Eduard Ralph`
     - `tracking-issue: https://github.com/eduralph/pdca-harness/issues/1118`
     - `created: <DD.MM.YYYY HH:MM>`

     Its Motivation links 0009 by relative path, as the decision it builds on. Here and
     below, "0009" means child 1's proposal AS IT EXISTS ON DO'S BASE: its actual number
     and its actual path (`draft/` or `accepted/`). If child 1 took another number, every
     reference, link and index-row position follows that number.
  2. **Sections.** It has the template's sections: Motivation, Design, Alternatives
     considered, Graduation criteria, Security impact, Backward compatibility and Open
     questions.
  3. **Design subsections.** The Design section has one clearly headed subsection for
     each of #1118's items 1, 2, 3 and 6. Each states a decision and the invariant it must
     hold, or names the point as an open question with options. Item 2 includes a
     classification table (see Design). **Must be DECIDED, never deferred:** the
     migration invariant (item 6); the `doctor` drift-check invariant (item 2: the
     instance's package-owned files match the installed version); and the classification
     table itself. Parameterization, the schema-migration choice and the namespaced
     `cli_name` may each be an open question, but only with at least two concrete options
     and a stated leaning. A bare "TBD" is a P1.
  4. **Index row.** A row
     `| [0010](draft/0010-installable-package-instance.md) | … | draft | [#1118](https://github.com/eduralph/pdca-harness/issues/1118) |`
     is added to the index in `docs/design/proposals/README.md`, directly after the 0009
     row, with the same number as criterion 1.
  5. **Docs checks.** The target's docs checkers pass on the result. These are
     `docs/publishing/tools/lint_docs.py` and `render_site.py --check`, with no dangling
     internal link, including the link to 0009.
  6. **Security impact.** It describes the new trusted and untrusted inputs in prose, as
     0005 and 0006 do: package-owned files written into the instance by `pdca sync`,
     instance overlays, and the migration's reference render. It does not cite
     `.oss-scanner/threat_model.md`, and no threat-model file is created or edited.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: write draft proposal 0010 and its index row, and nothing else. Out of scope:
  - re-deciding anything 0009 decides (package vs eject, PyPI, confinement, the test
    matrix); if 0010 finds a conflict with 0009, record it under Open questions;
  - editing 0009;
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - an ADR;
  - editing ADR-0007 or any accepted proposal;
  - the architecture chapters and the roadmap.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0010-installable-package-insta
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

Review of draft proposal 0010 for the packaged harness’s extension points, instance-file ownership and drift, schema evolution, and migration from Copier.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the four instance-side decisions, the contracts the draft must settle, and the scope inherited from proposal 0009. `brief.md:20`, `brief.md:86`, `docs/design/proposals/draft/0009-installable-package.md:348`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the presence check failed because both the 0010 draft and its index row were absent. The 0009 prerequisite was present. `docs/design/proposals/README.md:28`, `docs/design/proposals/README.md:29`. |
| C3 Change | PASS | The patch stays within the approved scope of one draft and its index entry. `docs/design/proposals/draft/0010-installable-package-instance.md:11`, `docs/design/proposals/README.md:29`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the design contracts by reading at sign-off — the presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no executable regression test. `brief.md:57`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Reconcile drift and preservation when the last Codex answer is turned off. Drift requires the conditional `AGENTS.md` to disappear, but sync must preserve its instance-owned instructions. An allowed answer change can therefore leave every model leaf blocked. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:164`, `docs/design/proposals/draft/0010-installable-package-instance.md:176`. |
| T1 Structure | PASS | The draft has the required lifecycle metadata and proposal sections, and the index places it immediately after its prerequisite. `docs/design/templates/proposal.md:1`, `docs/design/proposals/draft/0010-installable-package-instance.md:1`, `docs/design/proposals/README.md:28`. |
| T2 Shape | PASS | Independent lint and site render passed with the 0009 link intact, and the base’s relative-link checker reported zero broken links. Both frozen docs runs also passed. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | The frozen run reports 61 root tests and 4,079 offline driver tests with five skips. It provides baseline runtime coverage for this documentation change. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`. |
| T4 Contribution | N/A | The PR description is drafted after Check, and the contribution gate re-runs at publish to audit it. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Clarify whether `AGENTS.md` follows recorded answers or effective leaf routing. The target routed a Codex builder variant with all three family answers set to Claude, which excludes the file under the cited Copier rule. Effective routing can therefore change the expected asset set with all three declared drift inputs held fixed. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `copier.yml:54`, `template/src/pdca_harness/leaves.py:2264`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide with proposal 0009 whether operators can reasonably prepare a migration under the preserve-or-refuse rule — committed customizations in files the package must replace need to be moved before migration can succeed. `docs/design/proposals/draft/0010-installable-package-instance.md:220`, `docs/design/proposals/draft/0010-installable-package-instance.md:239`, `docs/design/proposals/draft/0010-installable-package-instance.md:310`. |

- The patched site rendered 78 pages. The base copies of the relative-link and ADR-index checkers passed, as did their six unit tests and the six permission-documentation tests. The frozen production-path scan found no added test to inspect. `gate-logs/C5-prod-path.log:10`.
- The T5 check evaluated the target’s Copier exclusion expression with three Claude family answers and got `AGENTS.md*`. On the same target, the real config loader and builder router selected the Codex variant for a high-difficulty brief. `copier.yml:54`, `template/src/pdca_harness/config.py:765`, `template/src/pdca_harness/leaves.py:2264`.
- Prior art was checked by affected path in GitHub’s merged `main` history and against the changed-file lists of all 14 closed, unmerged PRs returned by the repository search. The 0010 path had no merged history, the index history showed earlier proposals, and none of those 14 PRs touched either affected path. [Draft path history](https://github.com/eduralph/pdca-harness/commits/main/docs/design/proposals/draft/0010-installable-package-instance.md), [index history](https://github.com/eduralph/pdca-harness/commits/main/docs/design/proposals/README.md), [closed, unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue #1201 (proposal 0010, instance surface)

Scope: a docs-only patch (`docs/design/proposals/README.md` +1 row, new
`docs/design/proposals/draft/0010-installable-package-instance.md`). The "correctness" lens here
means two things: do the cited `path:line` facts hold on the target, and do the stated decisions
contradict each other or 0009? Severity follows the brief's rule (`brief.md:101-120`). Only a P0
or P1 gets `[impl]`. A P2 or P3 is an untagged advisory note.

**Result: I found no P0 or P1. Nothing here needs a rebuild or the human's adjudication.**

What I checked:

- **Citations.** I re-read about 40 cited `path:line` spans on `$PDCA_TARGET`. They include:
  - `leaves.py:150-157`, `:5447-5450`, `:8066-8081`;
  - `config.py:536-539`, `:903`, `:975-976`, `:1038-1046`;
  - `families.py:10-16`, `guard.py:56`, `cli.py:28-40`;
  - `copier.yml:33-54`, `:90-93`;
  - `docs/10-upgrading-an-instance.md:5-8`, `:34`, `:39`, `:47-58`, `:116-120`, `:147`, `:167-171`;
  - the template wrappers and role bodies (`builder.md.jinja:4`, `:10-22`, `:21`, `:25`, `:38-41`, `:46`);
  - `bootstrap-tools.sh:12-13`, `:22`, `:257-261`, `size-calibrate:591-592`, `pdca.toml.jinja:1136`;
  - ADR-0007 `:27-30`, ADR-0008 `:21-22`, ADR-0016 `:27`, `:34-36`, ADR-0018 `:4`, `:36-38`, and arch §10 Q7/Q10 (`:26`, `:29`).

  Each one supports the claim made from it.
- **Completeness of the classification table** (`0010-installable-package-instance.md:133-164`). I
  compared it with `ls -A template`, `template/.claude/*`, `template/scripts`, `template/docs` and
  `template/.github/workflows`. Every entry has a row, including the answers-file template and the
  conditional rows the brief requires.
- **0009 references.** Every section 0010 cites by name exists in
  `docs/design/proposals/draft/0009-installable-package.md`: "Core decision" `:47`, Item 4 `:76`,
  "Scope" `:112`, "Fitness to purpose" `:170`, Item 5 `:187`, suites 2/3, "Wheel contents" `:317`,
  "Instance surface" `:348-369`, alternative (c) `:379`. No decision from 0009 is decided again.
  The iteration-1 P1 is fixed: item 1 now lists artifact templates as a third overlay surface
  (`:73-77`), so the `templates/*.tpl` row (`:162`) and Security impact (`:352-357`) agree with it.
- **Internal consistency.** Four sets of rules agree with each other:
  - the drift invariant (`:182-192`);
  - the sync invariant (`:194-198`);
  - the migration invariant and its write list (`:238-255`);
  - the graduation criteria (`:316-329`).

  "Changed" is defined against the last package write for sync, and against the reference render
  for migration. Both are stated, and neither undercuts the other.
- **Gates.** `gate-logs/host-ci-docs.log` and `T2-docs` are green: lint OK, link audit OK. That
  includes the `../../architecture/…` link, which resolves to `docs/design/architecture/`.

Advisory notes (not gating, no rebuild):

- P2 (deferred to implementation) — **migration refuses on pdca-pdca's merge files.** pdca-pdca has
  almost certainly edited `.gitignore`, `CLAUDE.md` and `.claude/settings.json`. Under
  `docs/design/proposals/draft/0010-installable-package-instance.md:248-250`, each of those is
  refused. The documented way out (`:262-264`) has three steps: revert the instance lines, migrate,
  then re-add them. That round-trip is safe, but clumsy for the one instance that is meant to
  migrate. The Deferred list already holds the fix that would avoid it (`:461-462`, "accepts a
  merge file the operator split beforehand"). This note only flags that this item will probably
  need deciding before pdca-pdca can migrate cleanly.
- P3 — **wording.** `docs/design/proposals/draft/0010-installable-package-instance.md:28`: "Without
  the driver, that line is drawn anew." The driver stays; it is Copier's render that goes away.
  "Without the render" is probably what was meant.
- P3 — **citation range.** `docs/design/proposals/draft/0010-installable-package-instance.md:203`
  says "the loader reads every key with a default" and cites `config.py:630-692`. That span covers
  only the start of `Config.load`, up to the leaf parsing. The loader goes on past `:903` and
  `:975`, and 0010 itself cites those lines elsewhere. A wider range or a representative line would
  back "every key" more accurately.

Reuse, simplification and efficiency: nothing applies. The patch has no code, and the new index row
follows the existing row shape (`docs/design/proposals/README.md:29`).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the design contracts by reading at sign-off — the presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no executable regression test. `brief.md:57`, `gate-logs/C4-verify.log:10`.
- [ ] C5 Causal adequacy — P1 — Reconcile drift and preservation when the last Codex answer is turned off. Drift requires the conditional `AGENTS.md` to disappear, but sync must preserve its instance-owned instructions. An allowed answer change can therefore leave every model leaf blocked. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:164`, `docs/design/proposals/draft/0010-installable-package-instance.md:176`.
- [ ] T5 Judgment — P1 — Clarify whether `AGENTS.md` follows recorded answers or effective leaf routing. The target routed a Codex builder variant with all three family answers set to Claude, which excludes the file under the cited Copier rule. Effective routing can therefore change the expected asset set with all three declared drift inputs held fixed. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `copier.yml:54`, `template/src/pdca_harness/leaves.py:2264`.
- [ ] Validation — fitness-to-purpose — Decide with proposal 0009 whether operators can reasonably prepare a migration under the preserve-or-refuse rule — committed customizations in files the package must replace need to be moved before migration can succeed. `docs/design/proposals/draft/0010-installable-package-instance.md:220`, `docs/design/proposals/draft/0010-installable-package-instance.md:239`, `docs/design/proposals/draft/0010-installable-package-instance.md:310`.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0010-installable-package-insta
- [ ] **No single default rule for cells the brief does not list.** The brief says "**Cases:** none: one path, a document." It then states two local no-hold rules: Numbering "Never hold", and Facts that moved "A moved fact never blocks Do". Neither covers the cells below. Both rules point the same way. Adding one line would settle every cell below: "Any state not listed here: do not hold. Write against Do's base as it is, record the deviation under Open questions and in build-notes, and keep today's index shape." Without it, Do picks a policy for the 0009-absent cell itself, and Check finds a different one.
- [ ] **(A) The prerequisite is not yet built, and the brief does not say what Do does if 0009 is missing from the base.** `dependency-state.json` gives `"1200": {"exists": true, "state": "PLANNED"}`, and `docs/design/proposals/draft/` on `3192c44` holds only 0003–0006. The Falsifiability field says an absent 0009 "turns both red". It does not say whether Do holds, writes the draft with a placeholder link, or refuses. The brief also does not cover these cases:
- [ ] **(B) Sections of 0009 the brief cites without checking they exist.** The brief tells Do to cite 0009's "wheel-contents and support-shape sections" (Ordering note), "the constraint 0009 states" on namespaced `cli_name`, and "cite 0009 by section for every decision". The brief covers only a conflict with 0009 ("record it under Open questions"). It does not cover the case where 0009 has no such section or states no `cli_name` constraint. Facts that moved covers only facts about today's harness, at path:line. The `cli_name` decision is a P1 "MUST settle", and the namespacing need is real (`copier.yml:91-96`). So this cell decides whether Check raises a P1. Say whether Do then decides the point itself or lists it as an open question with options.
- [ ] **(D) Publish line vs verify line.** Criterion 5 and the Falsifiability field are judged on `$PDCA_VERIFY_BASE`, the folded integration branch that carries 0009. The target is `eduralph/pdca-harness @ main`. On a PR to `main` opened before #1200's PR merges, `.github/workflows/docs-check.yml` will run `render_site.py --check` and `.github/docs-check/docs_links.py` ("every relative link points at a tracked file", workflow lines 13-14 and 58-71). The link to 0009 then dangles there, and the `README.md` index row "directly after the 0009 row" has no 0009 row to follow. Both bundles also edit the same index table, so the two PRs conflict textually in any order. The brief does not say:
- [ ] **(E, minor) Which ref fixes the classification set.** The brief says "every top-level entry of `git ls-tree origin/main template/` on Do's base". Those are two refs: `origin/main` and the integration branch. They differ if anything folded into the wave touches `template/`. Name one. The integration base matches the rest of the brief. Facts that moved partly covers this, but it speaks of facts, not of the set to enumerate.
- [ ] **I could not check the brief against the tracker record, because there is none in the bundle.** This bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. So nothing here backs three claims the whole deliverable rests on:
- [ ] **ADR-0019 is mislabelled.** The brief's `Supersedes:` line says that at acceptance 0010 "contributes to the ADR that supersedes ADR-0007 in whole or in part (ADR-0019)". On the target, ADR-0019 already exists as `docs/design/adr/0019-supersession.md`, "# 0019. How a frozen document is superseded" (status Proposed). That is the supersession *process*, not a successor to ADR-0007. If Do copies this line into the proposal, the brief's own P1 rule ("a factual claim about today's harness is wrong at its cited path:line") makes it a self-inflicted P1. Reword it to "the ADR that supersedes ADR-0007, per the ADR-0019 process" and leave the successor unnumbered.
- [ ] **The P0 rule calls ADR-0018 accepted, but it is not.** The P0 definition reads "silently breaks an accepted ADR: 0008 stdlib-only, 0016 instances not pinned, or 0018 the proposal process". `docs/design/adr/0018-proposal-and-spec-process.md` has `status: Proposed`. ADR-0008 is Accepted, and ADR-0016 is Accepted with "Instances are not pinned" at `docs/design/adr/0016-strangler-migration.md:27`. A reviewer can argue whether a breach of 0018 is P0 at all, and that P0/P1 line decides whether a rebuild runs. Either call 0018 "proposed, honoured by convention" or drop it from the P0 list.
- [ ] **The prerequisite is still only PLANNED, and the branch target contradicts the stated base.** `dependency-state.json` lists `1200: {exists: true, state: "PLANNED"}`.
- [ ] **One of the two machine checks names a script that is not on the target.** Falsifiability names the advisory row as `engine/scripts/run-docs-check.sh`. That script exists nowhere in the target tree: `find` turns up only `template/engine/scripts/run-verify.sh`, and no `run-docs-check.sh`. If it lives only in the running instance, say so, as the brief does for `assemble.py:348` ("this instance's"). Otherwise criterion 5's second check cannot be run.
- [ ] **Criterion 3 has no pass/fail line, and the brief admits it.** Each subsection "states a decision and the invariant it must hold, or names the point as an open question with options". Every in-scope item may therefore pass as an open question, so a draft that decides nothing still meets criteria 1–4 and 6. Only the separate "Decision-level points the proposal MUST settle" list stops that, and it too allows "or list it as an open question". The brief should say which of the four points (parameterization, schema, migration invariant, namespaced `cli_name`) must be *decided* rather than deferred. The migration invariant reads as mandatory, but this is not stated as a criterion.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design contracts by reading at sign-off — the presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no executable regression test. `brief.md:57`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 — Reconcile drift and preservation when the last Codex answer is turned off. Drift requires the conditional `AGENTS.md` to disappear, but sync must preserve its instance-owned instructions. An allowed answer change can therefore leave every model leaf blocked. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:164`, `docs/design/proposals/draft/0010-installable-package-instance.md:176`.; T5 Judgment — P1 — Clarify whether `AGENTS.md` follows recorded answers or effective leaf routing. The target routed a Codex builder variant with all three family answers set to Claude, which excludes the file under the cited Copier rule. Effective routing can therefore change the expected asset set with all three declared drift inputs held fixed. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `copier.yml:54`, `template/src/pdca_harness/leaves.py:2264`.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

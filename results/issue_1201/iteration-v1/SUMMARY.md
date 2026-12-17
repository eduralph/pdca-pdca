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

Review draft proposal 0010 and its index entry for how packaged pdca-harness instances extend, sync, detect drift, and migrate under proposal 0009.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | #1118 assigns extension points, instance-file ownership and drift, schema evolution, and rendered-instance migration to this draft, with the package decision supplied by 0009. `docs/design/proposals/draft/0009-installable-package.md:350`, `brief.md:37`. |
| C2 Reproduction (red pre-fix) | N/A | This is a new design document. On the stashed baseline, an independent presence check failed because both the draft and its index row were absent. `docs/design/proposals/README.md:29`. |
| C3 Change | PASS | The patch stays within the approved draft-and-index scope, with the draft’s relative link resolving against the supplied 0009 and its index row immediately following 0009. `docs/design/proposals/draft/0010-installable-package-instance.md:20`, `docs/design/proposals/README.md:28`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Review the design criteria by reading at sign-off — the independent presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no test. `gate-logs/C4-verify.log:7`, `brief.md:57`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Reconcile migration’s file-preservation rule with the required `pdca.toml` conversion. A committed customization such as a gate row makes the file differ from the reference render, so the declared migration must refuse the rewrite it promises to perform. `docs/design/proposals/draft/0010-installable-package-instance.md:148`, `docs/design/proposals/draft/0010-installable-package-instance.md:230`, `docs/design/proposals/draft/0010-installable-package-instance.md:242`, `docs/design/proposals/draft/0010-installable-package-instance.md:340`, `docs/10-upgrading-an-instance.md:34`. |
| T1 Structure | PASS | The draft follows the proposal template’s frontmatter and section layout, covers all four assigned design items, and stays in the draft lifecycle. `docs/design/templates/proposal.md:19`, `docs/design/adr/0018-proposal-and-spec-process.md:32`, `docs/design/proposals/draft/0010-installable-package-instance.md:1`. |
| T2 Shape | PASS | The pinned docs toolchain passed lint, the 78-page render and link audit, and the other docs workflow checks. A deliberately broken 0009 link in a scratch copy made the renderer exit 1. `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen run completed 61 root tests and the 4,079-test driver suite with five driver skips. This docs-only patch leaves those suites as regression evidence. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the user-impact opener and tracker audit to its required publish rerun. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Reconcile the overlay contract with the drift invariant. Editing an overlay can change the body baked into a package-owned Claude wrapper with the package version and answers fixed. The classification also grants artifact-template overlays beyond the two surfaces Item 1 allows. `docs/design/proposals/draft/0010-installable-package-instance.md:66`, `docs/design/proposals/draft/0010-installable-package-instance.md:127`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `docs/design/proposals/draft/0010-installable-package-instance.md:168`, `docs/design/proposals/draft/0010-installable-package-instance.md:403`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide with 0009 whether to accept, rescope, or withdraw the instance design — the decision commits future work to an ownership boundary, a launch-blocking drift check, and a migration guarantee for configured instances. `docs/design/proposals/draft/0010-installable-package-instance.md:173`, `docs/design/proposals/draft/0010-installable-package-instance.md:223`, `docs/design/proposals/draft/0009-installable-package.md:348`. |

The production-path reference scanner independently found zero new test files, matching the gate’s “nothing to assert” output. The draft adds no executable capability probe or runtime guard. The independent docs run used Python 3.12 and the workflow’s pinned renderer dependencies. The post-patch relative-links check found 734 links and zero broken links, the ADR-index check found zero issues, and both sets of six docs tests passed. The full T3 run is adjudicated from its frozen log.

Prior art was checked by both changed paths. GitHub’s merged history on `main` showed 12 commits for the index and none for the new draft path. The file lists of all 14 closed, unmerged PRs contained neither path. Targeted searches of closed issues found no competing packaging proposal. Open PR #1206 carries the byte-identical prerequisite draft 0009. PR #1199 touches the shared index for a separate proposal. [Index history](https://github.com/eduralph/pdca-harness/commits/main/docs/design/proposals/README.md), [#1206](https://github.com/eduralph/pdca-harness/pull/1206), [#1199](https://github.com/eduralph/pdca-harness/pull/1199)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1201 (draft proposal 0010)

Lens: correctness defects the patch introduces, and reuse or simplification. The patch only touches docs: a new `docs/design/proposals/draft/0010-installable-package-instance.md` and one index row in `docs/design/proposals/README.md:29`, placed directly after the 0009 row as the brief requires. Both docs gates pass: `gate-logs/host-ci-docs.log` (gating) and `gate-logs/T2-docs.log` report lint clean and the link audit OK, so the relative link to `0009-installable-package.md` resolves. C4 exits 77 by design. I checked every cited `path:line` against `$PDCA_TARGET`. They all hold:

- `leaves.py:8066-8081`, `:150-157` and `:5447-5449`
- `families.py:9-15`
- `config.py:536-539`, `:975-976`, `:903`, `:630-690` and `:1038-1047`
- `guard.py:56`, `doctor.py:741-750` and `cli.py:28-40`
- `copier.yml:33-54` and `:90-93`
- `builder.md.jinja:4`, `:10-22`, `:21` and `:25`
- `agents/builder.md.jinja:38-41`
- `engine/README.md.jinja:8-11`
- `bootstrap-tools.sh:12` and `:257-261`
- `docs/10-upgrading-an-instance.md`, every cited range
- ADR-0007 `:26-30` and ADR-0016 `:34-36`

The 0009 section names the patch cites also exist on this base: "Core decision", "Package identity", "Wheel contents", "Item 4", "Item 5" with suites 2 and 3, "Fitness to purpose", "Constraints this design keeps", "Instance surface" items 1, 2, 3 and 6, and "Alternatives considered" (c). The classification table covers every top-level `template/` entry, including the dotfiles and the answers-file template, plus every entry under `.claude/`, `scripts/` and `docs/`.

Findings (severity follows the brief: only a P0 or P1 carries `[impl]`):

- NEEDS-HUMAN [impl] — P1 (two statements in the proposal contradict each other). The `templates/*.tpl` row says "a per-file overlay is item 1's" (`docs/design/proposals/draft/0010-installable-package-instance.md:156`). But item 1 decides that exactly "Two surfaces get one", role bodies and task prompts (`:66-72`), and templates are not one of them. The drift invariant (`:173-181`) then stops every model leaf on any edited P file. So an instance that has edited a template is pointed at an overlay that item 1 never defines. Fix either side in one line:
  - add artifact templates as a third overlay surface in item 1; or
  - say that the existing config extension point covers this: `paths.templates_dir` (`template/src/pdca_harness/config.py:903`, `template/pdca.toml.jinja:28`) already lets an instance read its own templates directory. That reuses an existing mechanism and is the simpler choice.
- P2 (deferred to implementation). `scripts/bootstrap-tools.sh` is class S, "read from the installed package" (`0010-…:151`). The script finds the instance by its own location: `ROOT="$(cd "$(dirname "$0")/.." && pwd)"` (`template/scripts/bootstrap-tools.sh:22`). It runs the instance-owned hooks and reads `pdca.toml` from that `ROOT` (`:260-261`). If the script runs from the package, `ROOT` is the install location, and the class-I `scripts/bootstrap-tools.d/` row (`0010-…:152`) stops being found without any error. The S classification can stand, but the subcommand has to resolve the instance root the way `size-calibrate` already does (`template/scripts/size-calibrate:592`, discovered from cwd). This could go in the "Deferred to implementation" list.
- P2 (deferred to implementation). The drift row fails on an "extra" package-owned file (`0010-…:176-177`). The sync invariant protects "a file the instance … added" (`:183-185`). Neither says whether a file the instance adds inside a P directory counts as "extra" and so stops all model leaves. Examples are a custom agent in `.claude/agents/`, a gate script in `scripts/checks/` or a `.tpl` in `templates/`. The two invariants do not contradict each other, but a reader could take them that way. One clause, "extra = a P path that sync would not write for these answers", would close it.
- P3. Item 1 says a hook in "the instance's own `.claude/settings.json`" refuses Do (`0010-…:90-92`, citing `template/src/pdca_harness/leaves.py:5447-5449`). The table makes `.claude/settings.json` package-owned (`0010-…:132`), so for a package instance only `settings.local.json` is the instance's. The claim about the code is accurate. Only the wording "instance's own" is stale against the document's own classification.

I found no correctness defect in the index row, the frontmatter or the internal links.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Review the design criteria by reading at sign-off — the independent presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no test. `gate-logs/C4-verify.log:7`, `brief.md:57`.
- [ ] C5 Causal adequacy — P1 — Reconcile migration’s file-preservation rule with the required `pdca.toml` conversion. A committed customization such as a gate row makes the file differ from the reference render, so the declared migration must refuse the rewrite it promises to perform. `docs/design/proposals/draft/0010-installable-package-instance.md:148`, `docs/design/proposals/draft/0010-installable-package-instance.md:230`, `docs/design/proposals/draft/0010-installable-package-instance.md:242`, `docs/design/proposals/draft/0010-installable-package-instance.md:340`, `docs/10-upgrading-an-instance.md:34`.
- [ ] T5 Judgment — P1 — Reconcile the overlay contract with the drift invariant. Editing an overlay can change the body baked into a package-owned Claude wrapper with the package version and answers fixed. The classification also grants artifact-template overlays beyond the two surfaces Item 1 allows. `docs/design/proposals/draft/0010-installable-package-instance.md:66`, `docs/design/proposals/draft/0010-installable-package-instance.md:127`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `docs/design/proposals/draft/0010-installable-package-instance.md:168`, `docs/design/proposals/draft/0010-installable-package-instance.md:403`.
- [ ] Validation — fitness-to-purpose — Decide with 0009 whether to accept, rescope, or withdraw the instance design — the decision commits future work to an ownership boundary, a launch-blocking drift check, and a migration guarantee for configured instances. `docs/design/proposals/draft/0010-installable-package-instance.md:173`, `docs/design/proposals/draft/0010-installable-package-instance.md:223`, `docs/design/proposals/draft/0009-installable-package.md:348`.
- [ ] P1 (two statements in the proposal contradict each other). The `templates/*.tpl` row says "a per-file overlay is item 1's" (`docs/design/proposals/draft/0010-installable-package-instance.md:156`). But item 1 decides that exactly "Two surfaces get one", role bodies and task prompts (`:66-72`), and templates are not one of them. The drift invariant (`:173-181`) then stops every model leaf on any edited P file. So an instance that has edited a template is pointed at an overlay that item 1 never defines. Fix either side in one line:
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Review the design criteria by reading at sign-off — the independent presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no test. `gate-logs/C4-verify.log:7`, `brief.md:57`.; C5 Causal adequacy — P1 — Reconcile migration’s file-preservation rule with the required `pdca.toml` conversion. A committed customization such as a gate row makes the file differ from the reference render, so the declared migration must refuse the rewrite it promises to perform. `docs/design/proposals/draft/0010-installable-package-instance.md:148`, `docs/design/proposals/draft/0010-installable-package-instance.md:230`, `docs/design/proposals/draft/0010-installable-package-instance.md:242`, `docs/design/proposals/draft/0010-installable-package-instance.md:340`, `docs/10-upgrading-an-instance.md:34`.; T5 Judgment — P1 — Reconcile the overlay contract with the drift invariant. Editing an overlay can change the body baked into a package-owned Claude wrapper with the package version and answers fixed. The classification also grants artifact-template overlays beyond the two surfaces Item 1 allows. `docs/design/proposals/draft/0010-installable-package-instance.md:66`, `docs/design/proposals/draft/0010-installable-package-instance.md:127`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `docs/design/proposals/draft/0010-installable-package-instance.md:168`, `docs/design/proposals/draft/0010-installable-package-instance.md:403`.; P1 (two statements in the proposal contradict each other). The `templates/*.tpl` row says "a per-file overlay is item 1's" (`docs/design/proposals/draft/0010-installable-package-instance.md:156`). But item 1 decides that exactly "Two surfaces get one", role bodies and task prompts (`:66-72`), and templates are not one of them. The drift invariant (`:173-181`) then stops every model leaf on any edited P file. So an instance that has edited a template is pointed at an overlay that item 1 never defines. Fix either side in one line:. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

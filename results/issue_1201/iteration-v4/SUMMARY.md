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

Review draft proposal 0010 for the packaged pdca-harness instance surface, covering extension points, file ownership and drift, schema evolution, and migration from Copier.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the four instance decisions, their acceptance criteria, and the boundary with proposal 0009. `brief.md:20`, `brief.md:86`, `docs/design/proposals/draft/0009-installable-package.md:348`. |
| C2 Reproduction (red pre-fix) | N/A | This is a new design document. The draft-and-index assertion exited 1 on the stashed base, establishing the pre-change baseline. `brief.md:9`, `docs/design/proposals/README.md:29`. |
| C3 Change | PASS | Both restored file blobs match the supplied patch. The changed paths are the draft and its index entry directly after the folded prerequisite. `docs/design/proposals/README.md:28`, `docs/design/proposals/draft/0010-installable-package-instance.md:20`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Assess the design criteria by reading at sign-off — the draft-and-index assertion went from exit 1 to 0, and the bundle verifier reached exit 77 because the patch contains only Markdown. `brief.md:57`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Reconcile the migration-success guarantee with its stated inspection limit. The draft promises refusal when an instance command depends on a retired asset, yet excludes commands assembled at runtime from inspection. A required gate can therefore break after a reported success. `docs/design/proposals/draft/0010-installable-package-instance.md:264`, `docs/design/proposals/draft/0010-installable-package-instance.md:275`, `template/Makefile:94`. |
| T1 Structure | PASS | The draft follows the proposal lifecycle and template. I checked the frontmatter, seven required sections, four numbered design subsections, and index placement. `docs/design/adr/0018-proposal-and-spec-process.md:30`, `docs/design/templates/proposal.md:19`, `docs/design/proposals/README.md:29`. |
| T2 Shape | PASS | Independent lint, site rendering, and the tracked Markdown checker passed, including the link to 0009. Both frozen docs logs also show clean render and link audits. `docs/design/proposals/draft/0010-installable-package-instance.md:20`, `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen root and offline suites passed. The local namespaced CLI render and both guard checks passed. The local rendered suite hit the same Bubblewrap ownership failure with and without the patch. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890`, `template/tests/test_leaf_sandbox_install.py:1295`. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The contribution gate deferred its substantive audit to the required publish rerun. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Define when ordinary gate commands switch to the installed driver. The draft permits a preparatory gate edit to invoke that driver while the instance remains rendered, conflicting with 0009's one-driver invariant. `docs/design/proposals/draft/0010-installable-package-instance.md:285`, `docs/design/proposals/draft/0010-installable-package-instance.md:526`, `docs/design/proposals/draft/0009-installable-package.md:55`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether pdca-pdca should adopt operator-run sync, drift that blocks model leaves, and an opt-in migration that can refuse before writing — these contracts determine the operational cost of moving to the package while wyrd-pdca stays rendered. `docs/design/proposals/draft/0010-installable-package-instance.md:181`, `docs/design/proposals/draft/0010-installable-package-instance.md:236`. |

### Evidence

- The target had 0009 in the stashed base. Docs lint and the site link audit passed on both legs, with 77 pages before the change and 78 after it. The restored-tree workflow checks also found zero broken relative links across 84 tracked Markdown files and zero ADR index problems. Both six-test workflow checker groups passed. The renderer exercised the brief's docs dependencies. Its first run used the default ignored Mermaid cache inside the disposable target, and the final run directed that cache to the review scratch directory. `.github/workflows/docs-check.yml:37`, `.github/workflows/docs-check.yml:46`, `.github/workflows/docs-check.yml:59`.
- The production-path scanner found zero added test files, matching the frozen gate. A scratch shell probe ran a gate whose program and target came from runtime values. It exited 0 with the fixture's Makefile present and 2 after that file was moved aside. This exercises the scenario behind C5. The proposal's migration command is future work. `template/scripts/checks/test_exercises_production.py:57`, `gate-logs/C5-prod-path.log:10`, `docs/design/proposals/draft/0010-installable-package-instance.md:538`.
- The two existing guard tests corroborated the draft's guard-off comparison. The frozen T3 log records 61 root tests and 4,079 offline driver tests with five skips. My local rendered suite had one failure in its optional host test. The sandbox exposed its Bubblewrap directory and executable as UID 65534, which the unchanged rule rejects because it requires UID 0. The isolated test failed on both sides of the patch. The render smoke test replaced its child environment, so that child used the system temporary directory for its fixtures. `template/tests/test_builder_sandbox_claude.py:1070`, `template/tests/test_builder_sandbox_claude.py:1230`, `template/src/pdca_harness/leaves.py:668`, `tests/test_render_and_run.py:78`, `gate-logs/T3-suite.log:3890`.
- I checked prior art by both affected paths. Upstream main had index history and no history for the 0010 path. None of the 14 closed, unmerged upstream PRs touched either path, and both literal-path searches of closed issues returned zero matches. The index overlap with open PR #1199 matches the brief's ordering note. `brief.md:79`, `brief.md:190`, `docs/design/proposals/README.md:28`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1201 (proposal 0010, round 4)

Lenses: correctness defects the patch introduces, and reuse or simplification. The patch is
docs only: a new `docs/design/proposals/draft/0010-installable-package-instance.md` and one
index row in `docs/design/proposals/README.md`. For a document, "correctness" means two
things: every cited `path:line` holds on the target, and the document does not contradict
itself in a way the brief grades P0 or P1.

## Verdict

**Clean on both lenses. I found no P0 or P1 defect introduced by this round.** Nothing here
is tagged `[impl]`, and nothing here needs a rebuild.

## What I verified on `$PDCA_TARGET`

- **Citations.** I spot-checked about 60 of the draft's `path:line` citations and every one
  resolves to the claimed content. They include:
  - `leaves.py:150-157`, `:2216`, `:3133-3135`, `:5447-5450`, `:6175-6180`, `:8066-8081`,
    `:1837-1839`, `:3001` and `:11714`;
  - `guard.py:56-59`, `gates.py:243` and `:1048`, `config.py:536-539`, `:903`, `:975-976`
    and `:1038-1046`, `cli.py:28-40`, `doctor.py:1126-1130`, `families.py:10-16`;
  - `copier.yml:33-54`, `:65-69`, `:90-93` and `:237-239`;
  - `template/pdca.toml.jinja:26`, `:446-448`, `:509`, `:649-651`, `:740-790`, `:1136` and
    `:1228`;
  - `template/Makefile:16`, `:24-25`, `:53-61` and `:85-95`;
  - `test_builder_sandbox_claude.py:1070-1071` and `:1230-1232`;
  - `docs/10-upgrading-an-instance.md:5-8`, `:34-39`, `:47-58`, `:116-120`, `:147` and
    `:167-171`;
  - ADR-0007 `:27-30`, ADR-0008 `:21-22`, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4` and
    `:36-38`;
  - `docs/design/architecture/10-quality-risks-glossary.md:26` and `:29` (Q7 and Q10).
- **Classification coverage.** The table at
  `docs/design/proposals/draft/0010-installable-package-instance.md:145-176` covers every
  top-level entry of `template/` and every entry under `template/.claude/`,
  `template/scripts/` and `template/docs/` on this base. That includes `.claude/commands/`,
  `.secret-guard/`, `scripts/checks/`, `scripts/install.ps1` and the answers-file template.
- **0009 cross-references.** The sections cited by name exist in
  `docs/design/proposals/draft/0009-installable-package.md`: "Core decision" `:47`, "Item 4"
  `:76`, "Item 5" `:187`, "Wheel contents" `:317`, "Constraints this design keeps" `:327`,
  "Instance surface" `:348`, alternative (c) in "Alternatives considered" `:379` and
  "Security impact" `:419`. The item-by-item constraints in 0009's `:348-368` are restated
  faithfully.
- **Gate evidence.** `gate-logs/host-ci-docs.log` reports that lint and the site link audit
  are clean, which covers the relative link to `0009-installable-package.md`. The index row
  sits directly after the 0009 row (`docs/design/proposals/README.md:29`).

## Advisory notes (no rebuild; the brief defers P2 and P3)

- P3 (wording) — `docs/design/proposals/draft/0010-installable-package-instance.md:111-113`
  says `init` and `sync` "write only instance assets shipped in its wheel", which restates
  0009's Item 2 constraint (`0009-installable-package.md:360-361`). But `:190` also has
  `init` write the **answers record**. The record is generated from the operator's answers
  and is not a shipped asset. The draft can be read consistently if the record counts as a
  shipped skeleton filled in with the answers, so this is not a P1 contradiction. A
  half-sentence at `:111-113` would remove the ambiguity, for example "…and the answers
  record they are filled from".
- P3 (precision) — `docs/design/proposals/draft/0010-installable-package-instance.md:379-380`,
  in Graduation, says "turning an answer off removes only the file it gates". Turning
  `ship_merge_guard` off also rewrites the builder and publisher wrappers, which drop their
  hook registration (`template/.claude/agents/builder.md.jinja:10-22`,
  `template/.claude/agents/publisher.md.jinja:11-21`). The Security impact section says this
  correctly at `:408-410`. The criterion is only about removal, so it is not wrong, but a
  test written from it literally might not assert the wrapper rewrite.
- Reuse / simplification: none. The draft points to existing mechanisms rather than
  inventing parallel ones: `[families.<name>]`, `_find_root`, `argv[0]` naming and the
  `notes_cmd` resolution in `doctor`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Assess the design criteria by reading at sign-off — the draft-and-index assertion went from exit 1 to 0, and the bundle verifier reached exit 77 because the patch contains only Markdown. `brief.md:57`, `gate-logs/C4-verify.log:10`.
- [ ] C5 Causal adequacy — P1 — Reconcile the migration-success guarantee with its stated inspection limit. The draft promises refusal when an instance command depends on a retired asset, yet excludes commands assembled at runtime from inspection. A required gate can therefore break after a reported success. `docs/design/proposals/draft/0010-installable-package-instance.md:264`, `docs/design/proposals/draft/0010-installable-package-instance.md:275`, `template/Makefile:94`.
- [ ] T5 Judgment — P1 — Define when ordinary gate commands switch to the installed driver. The draft permits a preparatory gate edit to invoke that driver while the instance remains rendered, conflicting with 0009's one-driver invariant. `docs/design/proposals/draft/0010-installable-package-instance.md:285`, `docs/design/proposals/draft/0010-installable-package-instance.md:526`, `docs/design/proposals/draft/0009-installable-package.md:55`.
- [ ] Validation — fitness-to-purpose — Decide whether pdca-pdca should adopt operator-run sync, drift that blocks model leaves, and an opt-in migration that can refuse before writing — these contracts determine the operational cost of moving to the package while wyrd-pdca stays rendered. `docs/design/proposals/draft/0010-installable-package-instance.md:181`, `docs/design/proposals/draft/0010-installable-package-instance.md:236`.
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
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm prior art by both affected paths before advancing the proposal. The brief records the merged-history conclusion, but the review copy has one synthetic commit and the bundle carries no closed or rejected work search. `brief.md:190`, `docs/design/proposals/README.md:28`.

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
- Iteration delta (if iterating): Not oversized: docs-only, well under the split threshold. Items 1–3 reviewed clean; keep the document whole. The repeated P1s come from Item 6 migration guarantees stated more strongly than migration can check. Fix both in the draft, DECIDED, not deferred to Open questions: 1. C5, the migration success guarantee (draft ~:264-275): do not promise "never reports success" over commands migration cannot read. Either (a) narrow the guarantee to commands it actually reads (pdca.toml rows plus the text of scripts they run), with runtime-assembled commands stated as an explicit residual risk; or (b) add a post-migration check that runs the instance's required gates once and reports success only if they pass. State exactly where the guarantee stops. 2. T5, the two-driver interval (draft ~:285 and the Open question at ~:526): the refusal's way out must not have the operator point a gate at the installed `pdca` while the instance is still rendered, because that breaks 0009's one-driver invariant (0009 "Core decision"). Decide it: either migration rewrites those command references itself in the same change (a narrow, explicit exception to the preservation invariant, listed in the diff for review), or the refusal says to remove the gate and re-add it after migration is committed. General: add no new absolute guarantee. Every decided invariant must be checkable as stated, or state its limit.
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

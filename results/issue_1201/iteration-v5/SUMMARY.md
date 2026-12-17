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

Review proposal 0010’s design for packaged-instance extension points, init/sync/drift, schema evolution, and migration from Copier-rendered instances.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a docs-only companion to 0009, specifies which invariants must be decided, and makes the prerequisite and verification limits explicit. `brief.md:20`, `brief.md:57`, `brief.md:81`. |
| C2 Reproduction (red pre-fix) | N/A | This is a new design proposal with no pre-existing runtime symptom to reproduce. The pre-fix deliverable check did return exit 1. `brief.md:9`, `brief.md:161`. |
| C3 Change | PASS | The patch stays within the approved scope of a draft and one index entry. Its companion link resolves on the supplied folded base. `docs/design/proposals/README.md:29`, `docs/design/proposals/draft/0010-installable-package-instance.md:20`. |
| C4 Verification (red→green) | N/A | The docs-only scope has no executable bundle test. The deliverable check went from exit 1 to 0 after restoration, and the verifier’s exit 77 supplies the human sign-off item for a design read. `brief.md:57`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Require the default-name launcher to resolve to the installed package before migration can report success. The draft exempts `pdca` by name, but after source retirement the existing PATH link still selected the editable launcher and broke the stock required gate’s command. `docs/design/proposals/draft/0010-installable-package-instance.md:272`, `docs/design/proposals/draft/0010-installable-package-instance.md:584`, `template/scripts/bootstrap-tools.sh:88`, `template/scripts/bootstrap-tools.sh:92`, `template/pdca.toml.jinja:1228`. |
| T1 Structure | PASS | The required draft frontmatter, seven proposal sections and four design items are present, and 0010 follows 0009 in the index. `docs/design/templates/proposal.md:19`, `docs/design/proposals/draft/0010-installable-package-instance.md:1`, `docs/design/proposals/README.md:28`. |
| T2 Shape | PASS | Docs lint, the full site render, tracked-link and ADR index checks passed. The renderer rejected a deliberately broken 0009 link in a separate control. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | The frozen run passed 61 render/update-compat tests and 4,079 offline driver tests with five skips. The local Claude builder suite also passed with three skips. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_builder_sandbox_claude.py:1230`. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check. The gate recorded the expected absence, and its substantive audit runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by both changed paths and the proposals directory — the local search found only the synthetic base and no withdrawn draft in the supplied tree, so merged history and closed or rejected work remain unverified. `brief.md:190`, `docs/design/proposals/README.md:19`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the proposed drift and migration guarantees suit pdca-pdca — the design leaves an interval when cycles can run without a removed gate, and indirect commands outside the inspection scope can still break after success. `docs/design/proposals/draft/0010-installable-package-instance.md:279`, `docs/design/proposals/draft/0010-installable-package-instance.md:300`. |

### Review evidence

- I rendered an instance with the stock `cli_name = "pdca"`, installed its editable launcher in `.venv`, and put the bootstrap-style link ahead of a separate non-editable install on PATH. The gate shell could load `pdca contribcheck --help` before source retirement. When I moved the rendered `src/` aside, the same command still resolved to the old launcher and exited 1 with `ModuleNotFoundError: No module named 'pdca_harness'`. The separate installed launcher returned 0 when invoked directly. This exercises the launcher transition the draft leaves open. `copier.yml:94`, `template/scripts/bootstrap-tools.sh:128`, `template/scripts/bootstrap-tools.sh:161`, `template/src/pdca_harness/gates.py:1047`.
- On the restored patch, the renderer built 78 pages, the tracked-link checker found zero broken links across 84 Markdown files, and the ADR checker found zero problems across 16 ADRs. The named docs-render dependencies were available and exercised. The production-path check had no added test to inspect, and the patch touches no runtime files or tests. `gate-logs/C5-prod-path.log:10`, `gate-logs/host-ci-docs.log:13`.
- I used the frozen logs for the instance-scoped wrappers. The disposable checkout has no release tags, so the complete historical update run rests on the frozen T3 log. The 0009 prerequisite is present and the patch was restored to its original working-tree state. `tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:95`, `gate-logs/T3-suite.log:3881`, `docs/design/proposals/README.md:28`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue_1201 (proposal 0010, docs only)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch is
docs only: a new draft `docs/design/proposals/draft/0010-installable-package-instance.md`
and one index row. "Correctness" here means: the cited lines say what the draft claims, the
links resolve, and the draft's own decisions agree with each other. Severity follows the
brief's rule (`brief.md:101-120`): this cycle handles only P0 and P1, and a P2 or P3 note
carries no `[impl]` tag.

## Findings

- P2 (deferred to implementation) — The success check treats a command named `pdca` as
  safe, but the draft's own note says a migrated instance can still hold a broken `pdca`.
  - The exemption is at `docs/design/proposals/draft/0010-installable-package-instance.md:294-295`.
    It assumes `pdca` is "the installed package's one console script after the move".
  - `cli_name` defaults to `pdca` (`copier.yml:90-93`). The rendered install puts that script
    in the instance's `.venv` (`template/pyproject.toml.jinja:16-17`, `template/Makefile:16`).
    It belongs to a different distribution, `{{ project_slug }}-pdca-harness`
    (`template/pyproject.toml.jinja:6`), which has the same import name, `pdca_harness`.
  - The draft's last Deferred bullet (`…-instance.md:602-604`) says this script "stays in the
    instance's `.venv` … and stops working once `src/` is removed".
  - So the stock T4 row `pdca contribcheck` (`template/pdca.toml.jinja:1228`) can pass the
    success check and then fail on its next run. That depends on whether the operator's
    `PATH` finds `.venv/bin` first. `:300-301` puts programs found through `PATH` outside
    the guarantee, so the draft as a whole stays consistent. But the reason given at `:294`
    is not true by itself.
  - A one-line fix, if the human wants it now: qualify the exemption, for example "unless
    that name is `pdca` and resolves to the installed package". Or add the shared-venv case
    (two distributions that both provide `bin/pdca` and `pdca_harness`) to the `cli_name`
    Deferred bullet. I do not tag this `[impl]`: it is about mechanism, and the brief defers
    such points.

## Citations checked (no defect)

I spot-checked the citations the Item 6 rework added or changed against `$PDCA_TARGET`. Each
one says what the draft claims:

- `gates.py:243` (gate rows run with `cwd=cfg.root`), `:694-696` (`host_ci` rows run from the
  patched tree) and `:1048` (`shell=True`);
- `template/Makefile:16`, `:24-25`, `:53-61` and `:85-95`;
- `template/pdca.toml.jinja:1136` and `:1228`;
- `doctor.py:1126-1130`, `cli.py:28-40` and `config.py:1038-1046`;
- `template/README.md.jinja:44-46` and `:108-110`, and `template/.gitignore.jinja:5`;
- `leaves.py:6175-6180`, and `test_builder_sandbox_claude.py:1070-1071` and `:1230-1232`;
- `guard.py:56-59`, and `copier.yml:33-54` and `:237-239`;
- `docs/10-upgrading-an-instance.md:34`, `:39`, `:53-57` and `:116-120`;
- ADR-0008 `:21-22`, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4` and `:36-38`;
- architecture §10, `:26` (Q7) and `:29` (Q10).

The relative link `0009-installable-package.md` resolves on the base. The ADR links resolve
too, including `0019-supersession.md`. The index row sits directly after the 0009 row, in
the table's existing shape (`docs/design/proposals/README.md:29`).

## Reuse and simplification

Nothing to raise. The draft reuses existing mechanisms rather than inventing new ones:
Copier's `_exclude` conditionals for rows, `doctor`'s `notes_cmd` resolution for matching
commands, and 0009's tamper-row stop for the drift row. The brief sets the draft's length
and depth.

## Gates

- `host-ci-docs`, `T2-docs` and `T3-suite` pass (`gate-logs/`).
- C4 is `unverifiable` (exit 77), as the brief expects for a docs-only patch
  (`brief.md:57-59`). The human judges it by reading.
- T4 is deferred to publish.

Apart from the P2 note above, I found no correctness defect the patch introduces.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — P1 — Require the default-name launcher to resolve to the installed package before migration can report success. The draft exempts `pdca` by name, but after source retirement the existing PATH link still selected the editable launcher and broke the stock required gate’s command. `docs/design/proposals/draft/0010-installable-package-instance.md:272`, `docs/design/proposals/draft/0010-installable-package-instance.md:584`, `template/scripts/bootstrap-tools.sh:88`, `template/scripts/bootstrap-tools.sh:92`, `template/pdca.toml.jinja:1228`.
- [ ] T5 Judgment — Confirm prior art by both changed paths and the proposals directory — the local search found only the synthetic base and no withdrawn draft in the supplied tree, so merged history and closed or rejected work remain unverified. `brief.md:190`, `docs/design/proposals/README.md:19`.
- [ ] Validation — fitness-to-purpose — Decide whether the proposed drift and migration guarantees suit pdca-pdca — the design leaves an interval when cycles can run without a removed gate, and indirect commands outside the inspection scope can still break after success. `docs/design/proposals/draft/0010-installable-package-instance.md:279`, `docs/design/proposals/draft/0010-installable-package-instance.md:300`.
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
- [ ] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): One-line fix only. Items 1–3 and the rest of Item 6 are accepted as they stand; the round-4 rework (bounded migration-success guarantee, "remove before, re-add after" for broken commands) is good, so do NOT rework it. Fix the C5 P1 at the `cli_name` exemption in "Migration success (decided invariant)" → "What the move takes away" (draft ~:276-277): the claim that a console script named `pdca` is "the installed package's one console script after the move" is false on its own. The rendered install's editable `pdca` launcher stays in the instance's `.venv` (and the bootstrap PATH link) after `src/` is removed, shadows the installed package, and breaks the stock gating T4 row `pdca contribcheck`. Qualify the exemption in one line, e.g. "unless that name is `pdca` and resolves to the installed package", so the rendered `pdca` script counts as something the move takes away when it would still be picked up. Keep it consistent with the existing "Where it stops" bullet (PATH) and the Deferred `cli_name` bullet. Change nothing else in the draft or the index row. Add no new guarantee, section or open question.
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

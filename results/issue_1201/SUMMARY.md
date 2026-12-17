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

Review proposal 0010 for packaged instance ownership, sync and drift, schema evolution, and migration, with this round focused on the `pdca` launcher exemption.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The round identifies when a migrated instance may keep a bare `pdca` gate command and why the old editable launcher can break the required T4 check. `brief.md:317`, `template/pdca.toml.jinja:1228`. |
| C2 Reproduction (red pre-fix) | PASS | A real rendered editable install reproduced the launcher failure. After moving `src/` aside, `pdca contribcheck --help` exited 1 when the bootstrap-style symlink won on `PATH` and exited 0 with the wheel-installed launcher first. `template/scripts/bootstrap-tools.sh:88`, `template/scripts/bootstrap-tools.sh:92`. |
| C3 Change | PASS | The supplied patch is confined to the draft and its index row. The revised launcher exemption is limited to resolving the installed package on migration’s `PATH`. `docs/design/proposals/README.md:29`, `docs/design/proposals/draft/0010-installable-package-instance.md:276`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the migration and drift guarantees by reading the proposal. The deliverable check exited 1 with the patch stashed and 0 after restoration, and the bundle verifier exited 77 because the docs-only patch ships no executable regression test. `docs/design/proposals/draft/0010-installable-package-instance.md:264`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | PASS | The exemption requires the command to resolve to the wheel-installed launcher, which catches a same-named editable launcher that shadows it. The reproduced import failure grounds that distinction. `docs/design/proposals/draft/0010-installable-package-instance.md:276`, `docs/design/proposals/draft/0010-installable-package-instance.md:585`. |
| T1 Structure | PASS | Draft frontmatter and all seven template sections are present, and the index places the draft immediately after its prerequisite. `docs/design/templates/proposal.md:19`, `docs/design/proposals/draft/0010-installable-package-instance.md:2`, `docs/design/proposals/README.md:28`. |
| T2 Shape | PASS | Lint, the 78-page render and internal-link audit, and the tracked Markdown link check passed. A missing 0009 link made the renderer exit 1 in the negative control. `docs/design/proposals/draft/0010-installable-package-instance.md:20`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen run completed 61 render/update tests and 4,079 offline driver tests with five skips. An independent run of 36 gate tests covering production-path checks, deferral, and publish passed. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the substantive audit re-runs at publish. `gate-logs/T4-contribution.log:10`, `template/pdca.toml.jinja:1219`. |
| T5 Judgment | NEEDS-HUMAN | Confirm prior art by both affected paths in merged history and closed or rejected work — the path-scoped local query returned only the synthetic base, and the brief records a merged-history conclusion without closed-work evidence. `brief.md:190`, `docs/design/proposals/README.md:28`, `docs/design/proposals/README.md:29`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the bounded command audit and the interval with affected gates removed are acceptable for pdca-pdca’s move — commands outside the audit can still fail after migration, and any cycle in the interval runs without the removed checks. `docs/design/proposals/draft/0010-installable-package-instance.md:280`, `docs/design/proposals/draft/0010-installable-package-instance.md:301`. |

### Evidence details

- The disposable target already included 0009. Stashing and restoring left the target matching the supplied patch. The comparison covers the delivered draft and index against the synthetic pre-patch tree. A prior-round draft was unavailable for a byte-for-byte comparison.
- The independent docs run used Python 3.12 and the workflow’s pinned renderer dependencies. The checker suites, permission-mode tests, tracked Markdown link scan, and ADR index scan passed. The links scanner covered 737 relative links in 84 tracked Markdown files. The frozen host parity log specifically records lint and site render/link audit. `.github/workflows/docs-check.yml:33`, `gate-logs/host-ci-docs.log:10`.
- The launcher probe used Copier to render the current template and installed the same code in two environments, one editable and one from a locally built wheel. It moved the rendered `src/` aside to exercise the effect the proposal describes. This exercised launcher selection and import, while C4 still requires judgment on the proposed migration contract. `template/pyproject.toml.jinja:16`, `docs/design/proposals/draft/0010-installable-package-instance.md:272`.
- The frozen production-path scanner found no added test to check. The full runtime totals come from the frozen log, which includes the release-history update suite that the one-commit reviewer target cannot reproduce. The two affected paths were queried explicitly with `git log --all -- <paths>`, and the target has no remote or release tags. `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:83`.
<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #1201, proposal 0010 (round 6)

Scope: `patch.diff`. It adds one docs-only draft and one index row. Every citation was checked on `$PDCA_TARGET`. This round's change is the one-line qualification of the `cli_name` exemption at `docs/design/proposals/draft/0010-installable-package-instance.md:292-297`.

**Verdict: clean on both lenses at P0/P1.** No finding needs an `[impl]` rebuild. Under the brief's severity rule (`brief.md:101-120`), the two notes below are P2/P3 advisories and do not trigger a rebuild.

Checked and correct:
- `template/pyproject.toml.jinja:16-17`: the `[project.scripts]` `{{ cli_name }}` entry.
- `template/Makefile:16` and `:53-61`: `make install` and the `.venv/.installed` bootstrap.
- `template/pdca.toml.jinja:1228`: the T4 row `{{ cli_name }} contribcheck`.
- `template/src/pdca_harness/gates.py:243`: the gate rows run with `cwd=cfg.root`.
- `template/.gitignore.jinja:5`: `.venv/` is ignored.
- 0009 "Package identity" (`docs/design/proposals/draft/0009-installable-package.md:69-74`): one console script, `pdca`.

The new clause matches the "Where it stops" PATH bullet (`:298-304`) and the Deferred `cli_name` bullet (`:600-605`). It adds no new guarantee, section or open question. The index row (`docs/design/proposals/README.md`, directly after 0009) is unchanged and correct. I could not compare this round's diff with `iteration-v5/patch.diff` because it is not among my inputs, so whether the rest of the draft stayed unchanged is left to the reviewer leaf.

## Findings

- P2 (deferred to implementation): the exemption at `docs/design/proposals/draft/0010-installable-package-instance.md:294-295` checks how `pdca` resolves on *migration's* `PATH`, at one moment. A gate row runs later with the driver's inherited `os.environ` (`template/src/pdca_harness/gates.py:1048`, `_merged_env` at `:1313-1317`). That environment can differ: an activated `.venv`, or the bootstrap PATH link that points `<cli>` at `.venv/bin` (`template/scripts/bootstrap-tools.sh:94-138`). The `.venv` link survives the move, because `.venv/` is gitignored and is no entry of `template/`. So `pdca` can resolve to the installed package when migration checks it and still pick up the dead rendered launcher when T4 runs. The "Where it stops" bullet (`:302`, "through `PATH`") already puts this outside the guarantee, so this is not a contradiction. A later implementation could close it by naming the stale `.venv/bin/<cli_name>` launcher and PATH link in the refusal or in `doctor`. That belongs with the Deferred `cli_name` bullet (`:600-605`). No rebuild this round.
- P3 (deferred to implementation): the Graduation criteria at `docs/design/proposals/draft/0010-installable-package-instance.md:418-419` have migration refuse only for "a `cli_name` other than `pdca`". The new qualification adds a second refusal case: `cli_name = pdca` that resolves to the rendered `.venv` launcher, not the installed package. No graduation fixture exercises it. Add that case when the implementation slice writes the migration tests. The round-5 sign-off said "Change nothing else", so this is not a rebuild item.

No other correctness, reuse or simplification findings in this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C4 Verification (red→green) — Judge the migration and drift guarantees by reading the proposal. The deliverable check exited 1 with the patch stashed and 0 after restoration, and the bundle verifier exited 77 because the docs-only patch ships no executable regression test. `docs/design/proposals/draft/0010-installable-package-instance.md:264`, `gate-logs/C4-verify.log:10`.
- [x] T5 Judgment — Confirm prior art by both affected paths in merged history and closed or rejected work — the path-scoped local query returned only the synthetic base, and the brief records a merged-history conclusion without closed-work evidence. `brief.md:190`, `docs/design/proposals/README.md:28`, `docs/design/proposals/README.md:29`.
- [x] Validation — fitness-to-purpose — Decide whether the bounded command audit and the interval with affected gates removed are acceptable for pdca-pdca’s move — commands outside the audit can still fail after migration, and any cycle in the interval runs without the removed checks. `docs/design/proposals/draft/0010-installable-package-instance.md:280`, `docs/design/proposals/draft/0010-installable-package-instance.md:301`.
- [x] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0010-installable-package-insta
- [x] **No single default rule for cells the brief does not list.** The brief says "**Cases:** none: one path, a document." It then states two local no-hold rules: Numbering "Never hold", and Facts that moved "A moved fact never blocks Do". Neither covers the cells below. Both rules point the same way. Adding one line would settle every cell below: "Any state not listed here: do not hold. Write against Do's base as it is, record the deviation under Open questions and in build-notes, and keep today's index shape." Without it, Do picks a policy for the 0009-absent cell itself, and Check finds a different one.
- [x] **(A) The prerequisite is not yet built, and the brief does not say what Do does if 0009 is missing from the base.** `dependency-state.json` gives `"1200": {"exists": true, "state": "PLANNED"}`, and `docs/design/proposals/draft/` on `3192c44` holds only 0003–0006. The Falsifiability field says an absent 0009 "turns both red". It does not say whether Do holds, writes the draft with a placeholder link, or refuses. The brief also does not cover these cases:
- [x] **(B) Sections of 0009 the brief cites without checking they exist.** The brief tells Do to cite 0009's "wheel-contents and support-shape sections" (Ordering note), "the constraint 0009 states" on namespaced `cli_name`, and "cite 0009 by section for every decision". The brief covers only a conflict with 0009 ("record it under Open questions"). It does not cover the case where 0009 has no such section or states no `cli_name` constraint. Facts that moved covers only facts about today's harness, at path:line. The `cli_name` decision is a P1 "MUST settle", and the namespacing need is real (`copier.yml:91-96`). So this cell decides whether Check raises a P1. Say whether Do then decides the point itself or lists it as an open question with options.
- [x] **(D) Publish line vs verify line.** Criterion 5 and the Falsifiability field are judged on `$PDCA_VERIFY_BASE`, the folded integration branch that carries 0009. The target is `eduralph/pdca-harness @ main`. On a PR to `main` opened before #1200's PR merges, `.github/workflows/docs-check.yml` will run `render_site.py --check` and `.github/docs-check/docs_links.py` ("every relative link points at a tracked file", workflow lines 13-14 and 58-71). The link to 0009 then dangles there, and the `README.md` index row "directly after the 0009 row" has no 0009 row to follow. Both bundles also edit the same index table, so the two PRs conflict textually in any order. The brief does not say:
- [x] **(E, minor) Which ref fixes the classification set.** The brief says "every top-level entry of `git ls-tree origin/main template/` on Do's base". Those are two refs: `origin/main` and the integration branch. They differ if anything folded into the wave touches `template/`. Name one. The integration base matches the rest of the brief. Facts that moved partly covers this, but it speaks of facts, not of the set to enumerate.
- [x] **I could not check the brief against the tracker record, because there is none in the bundle.** This bundle has no `notes.json` and no `sources/`; the cwd holds only `brief.md` and `dependency-state.json`. So nothing here backs three claims the whole deliverable rests on:
- [x] **ADR-0019 is mislabelled.** The brief's `Supersedes:` line says that at acceptance 0010 "contributes to the ADR that supersedes ADR-0007 in whole or in part (ADR-0019)". On the target, ADR-0019 already exists as `docs/design/adr/0019-supersession.md`, "# 0019. How a frozen document is superseded" (status Proposed). That is the supersession *process*, not a successor to ADR-0007. If Do copies this line into the proposal, the brief's own P1 rule ("a factual claim about today's harness is wrong at its cited path:line") makes it a self-inflicted P1. Reword it to "the ADR that supersedes ADR-0007, per the ADR-0019 process" and leave the successor unnumbered.
- [x] **The P0 rule calls ADR-0018 accepted, but it is not.** The P0 definition reads "silently breaks an accepted ADR: 0008 stdlib-only, 0016 instances not pinned, or 0018 the proposal process". `docs/design/adr/0018-proposal-and-spec-process.md` has `status: Proposed`. ADR-0008 is Accepted, and ADR-0016 is Accepted with "Instances are not pinned" at `docs/design/adr/0016-strangler-migration.md:27`. A reviewer can argue whether a breach of 0018 is P0 at all, and that P0/P1 line decides whether a rebuild runs. Either call 0018 "proposed, honoured by convention" or drop it from the P0 list.
- [x] **The prerequisite is still only PLANNED, and the branch target contradicts the stated base.** `dependency-state.json` lists `1200: {exists: true, state: "PLANNED"}`.
- [x] **One of the two machine checks names a script that is not on the target.** Falsifiability names the advisory row as `engine/scripts/run-docs-check.sh`. That script exists nowhere in the target tree: `find` turns up only `template/engine/scripts/run-verify.sh`, and no `run-docs-check.sh`. If it lives only in the running instance, say so, as the brief does for `assemble.py:348` ("this instance's"). Otherwise criterion 5's second check cannot be run.
- [x] **Criterion 3 has no pass/fail line, and the brief admits it.** Each subsection "states a decision and the invariant it must hold, or names the point as an open question with options". Every in-scope item may therefore pass as an open question, so a draft that decides nothing still meets criteria 1–4 and 6. Only the separate "Decision-level points the proposal MUST settle" list stops that, and it too allows "or list it as an open question". The brief should say which of the four points (parameterization, schema, migration invariant, namespaced `cli_name`) must be *decided* rather than deferred. The migration invariant reads as mandatory, but this is not stated as a criterion.
- [x] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm prior art by both affected paths before advancing the proposal. The brief records the merged-history conclusion, but the review copy has one synthetic commit and the bundle carries no closed or rejected work search. `brief.md:190`, `docs/design/proposals/README.md:28`.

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
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_1201 P2: migration's `pdca` resolution check is point-in-time on migration's PATH; a gate run later can still hit a stale `.venv/bin/<cli_name>` launcher or bootstrap PATH link — name it in the refusal or in `doctor` (draft :294-295, Deferred `cli_name` bullet).
- issue_1201 P3: add a graduation fixture for the second migration refusal case — `cli_name = pdca` resolving to the rendered `.venv` launcher, not the installed package (draft :418-419).

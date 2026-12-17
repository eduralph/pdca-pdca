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

Review of draft proposal 0010 and its index entry, covering packaged-instance extensions, file ownership, init and sync, drift detection, schema upgrades, and migration from Copier.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by both affected paths before advancing the proposal. The brief records the merged-history conclusion, but the review copy has one synthetic commit and the bundle carries no closed or rejected work search. `brief.md:190`, `docs/design/proposals/README.md:28`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the deliverable check exited 1 because the draft and index entry were absent. This is the expected pre-fix state for a new proposal. `docs/design/proposals/README.md:29`. |
| C3 Change | PASS | The patch adds the four requested design decisions and their index entry within the docs-only scope. `docs/design/proposals/draft/0010-installable-package-instance.md:46`, `docs/design/proposals/draft/0010-installable-package-instance.md:90`, `docs/design/proposals/draft/0010-installable-package-instance.md:204`, `docs/design/proposals/draft/0010-installable-package-instance.md:236`, `docs/design/proposals/README.md:29`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the migration and drift guarantees by reading the proposal. Restoring the patch changed the deliverable check from exit 1 to 0, and the bundle verifier exited 77 because the docs-only patch ships no executable test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Define when migration can report success if an existing required gate depends on a retired file. The draft removes an unchanged stock Makefile and preserves the gate command verbatim, so a migration can succeed while leaving a previously usable `make check` gate broken. `docs/design/proposals/draft/0010-installable-package-instance.md:250`, `docs/design/proposals/draft/0010-installable-package-instance.md:261`, `docs/design/proposals/draft/0010-installable-package-instance.md:492`, `template/Makefile:94`. |
| T1 Structure | PASS | Draft frontmatter, the companion link, the seven proposal sections and the index placement support the repository’s proposal lifecycle. `docs/design/proposals/draft/0010-installable-package-instance.md:1`, `docs/design/proposals/draft/0010-installable-package-instance.md:20`, `docs/design/proposals/README.md:29`, `docs/design/adr/0018-proposal-and-spec-process.md:32`. |
| T2 Shape | PASS | Reran the target’s docs checks with their pinned dependencies. The post-fix site audit, tracked links, ADR index and checker tests passed, and the tracked-link checker rejected a control where the new destination was excluded from the index. `.github/workflows/docs-check.yml:37`, `docs/design/proposals/README.md:29`. |
| T3 Runtime | PASS | The frozen run passed 61 template tests, including update compatibility, and completed 4,079 offline driver tests with five skips. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check, and the deferred audit runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Correct the security comparison with deletion of the guard file. The existing Claude builder refuses Do when the registration survives a missing guard file, while the supported guard-off rendering launches with neither. I reran both regression tests. `docs/design/proposals/draft/0010-installable-package-instance.md:364`, `template/src/pdca_harness/leaves.py:6175`, `template/tests/test_builder_sandbox_claude.py:1070`, `template/tests/test_builder_sandbox_claude.py:1230`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to advance 0010 with 0009 given the operator effort to migrate customized instances and keep package-owned files synchronized. Those costs determine whether the design can replace ongoing Copier maintenance for the intended adopters. `docs/design/proposals/draft/0010-installable-package-instance.md:197`, `docs/design/proposals/draft/0010-installable-package-instance.md:264`. |

The disposable base contained proposal 0009, and the supplied patch matched the restored tree. The base and patched docs site both passed lint and link audit, at 77 and 78 pages respectively. The post-fix tracked-link run checked 737 links with zero broken. The frozen T2 and host-CI wrappers reported lint and site audit success. The frozen C5 scanner reported no added test file to inspect. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `gate-logs/C5-prod-path.log:10`.

For the migration finding, a dry run of the stock Makefile's `check` target exited 0 with the file present and exited 2 with “No rule to make target 'check'” with the file absent. This models the configured command before and after the documented removal. The proposal itself adds no migration command to exercise. `template/Makefile:94`, `docs/design/proposals/draft/0010-installable-package-instance.md:248`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1201 (draft proposal 0010)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch
changes docs only: a new draft, `docs/design/proposals/draft/0010-installable-package-instance.md`,
and one index row in `docs/design/proposals/README.md:29`. So "correctness" here means two
things. First, every cited path:line must be true. Second, the decisions must not contradict
each other.

**Result: no P0 or P1 findings, so nothing is tagged `[impl]`.**

- I spot-checked about 50 of the cited `path:line` claims against the target. Every one
  holds. The checked citations include:
  - the `leaves.py` lines 150-157, 2216, 3133-3135, 5447-5450, 8066-8081, 1837-1839, 3001
    and 11714;
  - `config.py:536-539`, `:903`, `:975-976` and `:1038-1046`, plus `cli.py:28-40` and
    `guard.py:56`;
  - `copier.yml` lines 13, 33-54 and 65-69;
  - every `docs/10-upgrading-an-instance.md` line the draft cites;
  - ADR-0007:27-30, ADR-0008:21-22, ADR-0016:27 and :34-36, and ADR-0018:4 and :36-38;
  - Q7 and Q10 at `docs/design/architecture/10-quality-risks-glossary.md:26` and `:29`.

  The draft also cites 0009 by section. Those labels all exist in
  `docs/design/proposals/draft/0009-installable-package.md`: "Package identity" at :69,
  "Item 4" at :76, "Fitness to purpose" at :170, "Item 5" at :187 (suites 2 and 3 at
  :205-214), "Wheel contents" at :317, "Instance surface" at :348, and alternative (c) at
  :379.
- The classification table covers every entry that `git ls-tree HEAD template/` lists on
  this base, plus the full contents of `template/.claude/`, `template/scripts/` and
  `template/docs/`. None is missing.
- The fixes from rounds 1 and 2 are consistent with the rest of the draft:
  - Overlays now cover three surfaces, artifact templates included (`:54-65`).
  - Answers live in a separate answers record, so migration leaves `pdca.toml`
    byte-identical (`:170-179`, `:261-262`).
  - `AGENTS.md` and the interactive wrappers are written whatever the families (`:113-121`,
    `:138`).
  - The drift invariant (`:181-195`) now has three inputs: the package version, the answers
    and the overlays. `pdca.toml` routing is no longer one of them.

  I found no remaining case where one stated invariant is broken by another decision in the
  draft.
- P3 (deferred to implementation): the `.claude/agents/*.md` row is classed P
  (`docs/design/proposals/draft/0010-installable-package-instance.md:129`), but the rule at
  `:160-161` makes an agent the instance adds under `.claude/agents/` instance-owned (I). The
  text resolves this, but the row would be clearer as "every shipped wrapper".
- P2 (deferred to implementation): `README.md` is classed I as "the instance repository's own
  scaffolding" (`docs/design/proposals/draft/0010-installable-package-instance.md:140`).
  However, `template/README.md.jinja:44-46`, `:108-110` is harness-usage text built on
  `make install`, `make setup` and `sudo make sandbox-install`. Migration leaves every
  I file byte-identical (`:261`, `:398`) and removes the `Makefile` (D, `:141`). A migrated
  instance's README would therefore document commands that no longer exist. Separately,
  whatever skeleton `pdca init` writes would never follow the package again. This concerns
  how the skeleton is written, not a decision, so per the brief's severity rule it gets no
  tag.

Nothing to report on the reuse and simplification lens: the change is prose and an index
row, with no code. The gate evidence agrees:
- `host-ci-docs` and `T2-docs` pass, so the link to 0009 and the index row resolve.
- C4 reports unverifiable (exit 77) by design for a docs-only change (`brief.md`
  "Falsifiability").
- T4 is deferred to publish.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by both affected paths before advancing the proposal. The brief records the merged-history conclusion, but the review copy has one synthetic commit and the bundle carries no closed or rejected work search. `brief.md:190`, `docs/design/proposals/README.md:28`.
- [ ] C4 Verification (red→green) — Judge the migration and drift guarantees by reading the proposal. Restoring the patch changed the deliverable check from exit 1 to 0, and the bundle verifier exited 77 because the docs-only patch ships no executable test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.
- [ ] C5 Causal adequacy — P1 — Define when migration can report success if an existing required gate depends on a retired file. The draft removes an unchanged stock Makefile and preserves the gate command verbatim, so a migration can succeed while leaving a previously usable `make check` gate broken. `docs/design/proposals/draft/0010-installable-package-instance.md:250`, `docs/design/proposals/draft/0010-installable-package-instance.md:261`, `docs/design/proposals/draft/0010-installable-package-instance.md:492`, `template/Makefile:94`.
- [ ] T5 Judgment — P1 — Correct the security comparison with deletion of the guard file. The existing Claude builder refuses Do when the registration survives a missing guard file, while the supported guard-off rendering launches with neither. I reran both regression tests. `docs/design/proposals/draft/0010-installable-package-instance.md:364`, `template/src/pdca_harness/leaves.py:6175`, `template/tests/test_builder_sandbox_claude.py:1070`, `template/tests/test_builder_sandbox_claude.py:1230`.
- [ ] Validation — fitness-to-purpose — Decide whether to advance 0010 with 0009 given the operator effort to migrate customized instances and keep package-owned files synchronized. Those costs determine whether the design can replace ongoing Copier maintenance for the intended adopters. `docs/design/proposals/draft/0010-installable-package-instance.md:197`, `docs/design/proposals/draft/0010-installable-package-instance.md:264`.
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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the migration and drift guarantees by reading the proposal. Restoring the patch changed the deliverable check from exit 1 to 0, and the bundle verifier exited 77 because the docs-only patch ships no executable test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 — Define when migration can report success if an existing required gate depends on a retired file. The draft removes an unchanged stock Makefile and preserves the gate command verbatim, so a migration can succeed while leaving a previously usable `make check` gate broken. `docs/design/proposals/draft/0010-installable-package-instance.md:250`, `docs/design/proposals/draft/0010-installable-package-instance.md:261`, `docs/design/proposals/draft/0010-installable-package-instance.md:492`, `template/Makefile:94`.; T5 Judgment — P1 — Correct the security comparison with deletion of the guard file. The existing Claude builder refuses Do when the registration survives a missing guard file, while the supported guard-off rendering launches with neither. I reran both regression tests. `docs/design/proposals/draft/0010-installable-package-instance.md:364`, `template/src/pdca_harness/leaves.py:6175`, `template/tests/test_builder_sandbox_claude.py:1070`, `template/tests/test_builder_sandbox_claude.py:1230`.. Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 11 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

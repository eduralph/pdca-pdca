# Result — issue 1200 / installable-package-proposal-core

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: a draft enhancement proposal,
  `docs/design/proposals/draft/0009-installable-package.md`. It makes the core decision:
  pdca-harness is distributed as a PyPI-installable package by default, and Copier
  rendering is kept as an explicit "eject". It also settles #1118's package-side items:
  4 (confinement of the installed package), 5 (support shape and test matrix) and 7
  (PyPI distribution). The maintainer can then accept, rescope or withdraw it.
- Success criterion: 
  1. **The file.** `docs/design/proposals/draft/0009-installable-package.md` exists
     (see Numbering). It is built from `docs/design/templates/proposal.md` and has this
     frontmatter:
     - `type: proposal`
     - `status: draft`
     - `author: Eduard Ralph`
     - `tracking-issue: https://github.com/eduralph/pdca-harness/issues/1118`
     - `created: <DD.MM.YYYY HH:MM>`
  2. **Sections.** It has the template's sections: Motivation, Design, Alternatives
     considered, Graduation criteria, Security impact, Backward compatibility and Open
     questions.
  3. **Design subsections.** The Design section has one clearly headed subsection for
     each of:
     - the core decision (package by default, explicit eject, and what an eject is);
     - item 4, confinement;
     - item 5, support shape and test matrix;
     - item 7, PyPI distribution.

     Each states a decision and the invariant that decision must hold, or names the point
     as an open question with options. **Three points must be DECIDED, never deferred to
     Open questions:** the core decision (package by default, explicit eject); the
     confinement invariant (item 4); and the release-candidate invariant (a plain
     `pip install` never selects an RC). Deferring any of the three is a P1.
     There is also one short subsection, "Instance surface", which says that items 1, 2, 3
     and 6 are specified in the companion draft tracked by
     [#1201](https://github.com/eduralph/pdca-harness/issues/1201). It names, in one
     sentence each, the constraints 0009 places on them. **Refer to the companion only by
     its issue link, never by a proposal number or a relative file link.** The companion
     file does not exist on Do's base, so a file link dangles and fails criterion 5. Its
     number is not fixed until it is built, so a number could be wrong, or could even be
     this draft's own number under the Numbering fallback.
  4. **Index row.** A row
     `| [0009](draft/0009-installable-package.md) | … | draft | [#1118](https://github.com/eduralph/pdca-harness/issues/1118) |`
     is added to the index in `docs/design/proposals/README.md`. It uses the same number
     as criterion 1, and goes directly after the highest-numbered row on Do's base (the
     0007 row today, or the 0008 row if #1199 has merged).
  5. **Docs checks.** The target's docs checkers pass on the result. These are
     `docs/publishing/tools/lint_docs.py` and `render_site.py --check`, with no dangling
     internal link.
  6. **Security impact.** It describes the new trusted and untrusted inputs in prose, as
     `0005-disposable-job-vm.md` and `0006-least-privilege-agent-identity.md` do:
     - the PyPI package;
     - the release workflow with OIDC trusted publishing;
     - package files that live outside the instance.

     It does not cite `.oss-scanner/threat_model.md`, which the target does not have. No
     threat-model file is created or edited.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: write draft proposal 0009 and its index row, and nothing else. Out of scope:
  - items 1, 2, 3 and 6 beyond the one-sentence constraints in criterion 3; they belong
    to the companion (#1201);
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - registering the PyPI name;
  - an ADR (ADR-0018: acceptance produces the ADR);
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
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0009-installable-package.md)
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

Review draft proposal 0009 for making PyPI installation the default, retaining Copier as an explicit eject path, and defining package confinement, release coverage, and publishing.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The draft has a clear package-side scope and gives the companion a defined boundary for instance-side decisions. The path-based prior-art check found no competing packaging proposal. `docs/design/proposals/draft/0009-installable-package.md:42`, `docs/design/proposals/draft/0009-installable-package.md:291` |
| C2 Reproduction (red pre-fix) | N/A | This is a new design document with no behavioral bug to reproduce. Stashing the patch made the draft-and-index presence check fail with exit 1. `docs/design/proposals/README.md:28` |
| C3 Change | PASS | The diff adds the draft and its index row immediately after 0007, the highest proposal on the reviewed base. The companion is identified by its issue link. `docs/design/proposals/README.md:27`, `docs/design/proposals/draft/0009-installable-package.md:293` |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the design commitments at sign-off — the draft-and-index check went red→green, and docs lint and link auditing passed on both trees. The bundle verifier returned 77 because the docs-only patch has no behavioral test. `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN | Decide whether to keep RCs off public PyPI or qualify the guarantee for registry-side removals — the project cannot prevent PyPI from removing the last eligible final, and an isolated pip 26.3.1 dry run selected the RC when the final was absent. `docs/design/proposals/draft/0009-installable-package.md:219`, `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:461` |
| T1 Structure | PASS | The required frontmatter and all seven template sections are present, including graduation criteria and the three new trust inputs. The proposal stays in draft and calls for a superseding ADR at acceptance. `docs/design/proposals/draft/0009-installable-package.md:1`, `docs/design/proposals/draft/0009-installable-package.md:66`, `docs/design/proposals/draft/0009-installable-package.md:331` |
| T2 Shape | PASS | The patched tree passed the rerun of docs lint, the 77-page site render and link audit, and the tracked-link and ADR index checks. Both frozen docs logs also show successful lint and render audits. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed 61 root tests including the Copier update cases and ran 4,079 offline driver tests with five skips. The review copy has no release tags or Copier for a full replay. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878` |
| T4 Contribution | N/A | The contribution gate deferred because the PR description had yet to be drafted. The substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Define the trust placed in PyPI owners and maintainers. Their token-based upload rights survive OIDC registration, so the stated workflow-only claim leaves an upload path outside the tested-artifact gate. `docs/design/proposals/draft/0009-installable-package.md:205`, `docs/design/proposals/draft/0009-installable-package.md:358`, `docs/design/proposals/draft/0009-installable-package.md:367` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether administrator-owned installs and upgrades are acceptable as the Linux default, with Copier eject as the best-effort path on macOS and native Windows — the protection against leaf writes changes who can install, upgrade, and operate the harness. `docs/design/proposals/draft/0009-installable-package.md:117`, `docs/design/proposals/draft/0009-installable-package.md:130`, `docs/design/proposals/draft/0009-installable-package.md:153` |

### Evidence

- Prior art was checked by path in merged history through the recorded base and against the current main branch for the index and exact draft path. The file lists of all 14 closed-unmerged PRs had no match in the proposals index or draft directory. Open PR #1199 reserves 0008 and also edits the index. The packaging work in the tracker is #1118 and its two child issues. [Proposal index history](https://github.com/eduralph/pdca-harness/commits/main/docs/design/proposals/README.md), [#1199 changed files](https://github.com/eduralph/pdca-harness/pull/1199/files), [#1118](https://github.com/eduralph/pdca-harness/issues/1118).
- After the stash comparison, the original patch was restored and passed the reverse-apply check. The docs renderer and its dependencies ran directly on both trees. The patched tree passed the checker self-tests and permission-mode docs tests, and the 12 workflow and secret-guard tests rerun locally. The frozen production-path scan reports no new test to inspect. `gate-logs/C5-prod-path.log:10`
- The pip check used local fixture wheels with the same Python floor and wheel tag. With versions `1.0` and `2.0rc1` available, pip chose `1.0`. With only `2.0rc1` available, pip chose the RC without `--pre`. This exercises the installer behavior. Live release controls remain a design dependency. [pip 26.0 release notes](https://pip.pypa.io/en/stable/news/#v26-0).
- PyPI documents that owners and maintainers can upload releases. Its upload implementation can accept a user-token upload to a project with a registered Trusted Publisher and warn the project's collaborators afterward. This leaves registry roles inside the draft's release trust boundary. [PyPI collaborator roles](https://docs.pypi.org/project-management/managing-collaborators/#collaborator-roles), [Warehouse upload implementation](https://github.com/pypi/warehouse/blob/main/warehouse/forklift/legacy.py).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: proposal 0009 (installable package)

**Lens:** this review looks for correctness defects the patch introduces, and for chances to reuse or simplify. The patch is docs-only: it adds `docs/design/proposals/draft/0009-installable-package.md` and one index row in `docs/design/proposals/README.md`. The "code" here is the factual claims, the cited path:lines and the links. I checked them against the target at `$PDCA_TARGET` (base `3192c44`).

**Verdict: clean on both lenses.** There is no P0 or P1 finding and no `[impl]` item. Two P3 notes follow. Under the brief's severity rule they need no rebuild.

## What I verified (no finding)

- **`leaves.py` citations hold.** `template/src/pdca_harness/leaves.py:664` (`SANDBOX_BIN_DIR`), `:668-678` (`_root_owned_unwritable`), `:693-718` (`sandbox_bin_dir`), `:6288-6301` (the claude builder's seed denies `root` and `bundle_root`, at `:6299`) and `:4532-4537` (`_fenced` names the bundle root) all say what the draft claims. The file has 11,797 lines, as the draft states.
- **Template and install citations hold.** These all match: `template/Makefile:16`, `:53-61` and `:77-78`; `template/scripts/install.ps1:1-14`; `template/scripts/bootstrap-tools.sh:79-88` (`pip install -e`); `template/scripts/install-leaf-sandbox.sh:36`; `template/src/pdca_harness/guard.py:56`; `template/pyproject.toml.jinja:1-3`, `:6`, `:7`, `:9`, `:10`, `:14` and `:17`; and `copier.yml:13` and `:90-97`.
- **CI and test claims hold.**
  - `.github/workflows/render-check.yml:26` is `ubuntu-latest` and `:38` is Python 3.12.
  - The draft says only two workflows request `id-token: write`. A grep finds exactly two: `scorecard.yml:23` and `triage-priority.yml:87`.
  - `tests/test_workflows.py:1-13` and `:79-83` match.
  - The predecessor-selection caveat at `tests/test_update_compat.py:55-69` is correct: `--merged HEAD` includes a tag on HEAD itself.
- **ADR and document citations hold.** These match: ADR-0007 `:13-15`, `:21-22` and `:29-30`; ADR-0008 `:19-20`; ADR-0016 `:27` and `:34-36`; ADR-0018 `:4` and `:30-45`; ADR-0019 `:21-33`; 0006 `:510-524`; `docs/10-upgrading-an-instance.md:18`, `:87-101`; `08-crosscutting-concepts.md:160-161`; `10-quality-risks-glossary.md:20`, `:26-29` and `:46`; `docs/04-do.md:1220-1222`; `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`; and `template/agents/act.md.jinja:37-42`.
- **Index row and frontmatter are correct.** The row sits directly after the 0007 row, the highest on base (`docs/design/proposals/README.md:27`). The frontmatter mirrors the 0006 peer. The companion is referenced only as the #1201 issue link. The `T2-docs` and `host-ci-docs` gate logs report "link audit OK".
- **No internal contradiction found.** The two contradictions carried forward from the earlier rounds are resolved in this text:
  - eject vs. confinement: the item 4 "Scope" paragraph, `docs/design/proposals/draft/0009-installable-package.md:122-133`;
  - macOS vs. release CI: `:157-160` and `:178-182`.

## Advisory notes (P3, deferred to implementation; no `[impl]`)

- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:223-224` says "The wheel is built from the sdist, so the suites that install the wheel exercise the sdist too." That is only partly true. Building the wheel exercises the sdist's build path. It does not exercise any sdist content the wheel leaves out, and it does not exercise a source install. Wording such as "the sdist's build is exercised by producing the tested wheel" would claim no more than the evidence shows. This is a wording point only; no decision changes.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:300-301` says "`doctor` warns when an instance is behind it", meaning the newest final. Two things are left unsaid:
  - Under Open question 4, option (a) (one environment per host, `:445`), the installed version belongs to the host, not the instance.
  - The check has to read the index over the network.

  The draft does not say what `doctor` does when the index cannot be reached. Because the check only warns, failing open looks right, but the text should say so. This belongs in the "Deferred to implementation" list (`:449`); it is not a design defect.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, and docs lint and link auditing passed on both trees. The bundle verifier returned 77 because the docs-only patch has no behavioral test. `gate-logs/C4-verify.log:10`
- [ ] C5 Causal adequacy — Decide whether to keep RCs off public PyPI or qualify the guarantee for registry-side removals — the project cannot prevent PyPI from removing the last eligible final, and an isolated pip 26.3.1 dry run selected the RC when the final was absent. `docs/design/proposals/draft/0009-installable-package.md:219`, `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:461`
- [ ] T5 Judgment — P1 — Define the trust placed in PyPI owners and maintainers. Their token-based upload rights survive OIDC registration, so the stated workflow-only claim leaves an upload path outside the tested-artifact gate. `docs/design/proposals/draft/0009-installable-package.md:205`, `docs/design/proposals/draft/0009-installable-package.md:358`, `docs/design/proposals/draft/0009-installable-package.md:367`
- [ ] Validation — fitness-to-purpose — Decide whether administrator-owned installs and upgrades are acceptable as the Linux default, with Copier eject as the best-effort path on macOS and native Windows — the protection against leaf writes changes who can install, upgrade, and operate the harness. `docs/design/proposals/draft/0009-installable-package.md:117`, `docs/design/proposals/draft/0009-installable-package.md:130`, `docs/design/proposals/draft/0009-installable-package.md:153`
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0009-installable-package.md)
- [ ] **The numbering fallback runs into the companion's number.** The brief says: "If 0009 is taken on Do's base, take the next free number above it … Never hold." It also hard-codes the companion as "the companion draft 0010 (tracked by #1201)" (criterion 3), and the header says "proposal 0010 (child 2)". The next free number above 0009 is 0010. In that cell Do would file this proposal as 0010, while its "Instance surface" subsection says items 1, 2, 3 and 6 are "specified in the companion draft 0010", which would mean itself. The brief should say how to refer to the companion: by tracking issue #1201 only, with no number, or as "the next number after this one". It should also say whether 0010 is reserved for the companion the way 0008 is reserved for #1199. Today nothing reserves it: the only "0010" on the target is ADR-0010 (`docs/design/adr/README.md:66`), and `docs/design/proposals/draft/` stops at 0006.
- [ ] **It is not said whether to link to the companion or only name it.** The companion file does not exist on the target (`docs/design/proposals/draft/` has 0003–0006 only), and it will not exist on Do's base because it is "the next wave". Criterion 3 asks Do to name 0010, and criterion 5 / Falsifiability say a "broken relative link … turns both red". A natural Markdown link such as `[0010](0010-….md)` therefore fails the gating `host-ci-docs` row. That is exactly the out-of-the-clean-path round this leaf exists to prevent. State the rule: refer to the companion by issue link (`#1201`) and plain text, never by a relative file link.
- [ ] **#1199 merged before Do's base is a state the Ordering note does not cover.** The note says "Insert the 0009 row after the 0007 row; whichever PR merges second rebases a one-line conflict". That covers #1199 open and #1199 merging after this PR. It does not cover #1199 already merged on Do's base. Then the 0008 row follows the 0007 row (`docs/design/proposals/README.md:22` is the 0007 row today), and "after the 0007 row" taken literally puts 0009 above 0008. Say "insert after the highest-numbered row", or say which of the two the reviewer accepts. The closed-unmerged #1199 cell is covered by "never take it, even if it is still free". If #1199 is renumbered or withdrawn, the brief is silent. That falls under the "Never hold" default and is a minor cell.
- [ ] **I could not check the brief against the tracker thread.** The bundle has no `notes.json` and no `sources/`; only `brief.md` is in the sandbox. So these claims rest on the brief alone, and no reviewer can check them against the thread:
- [ ] **Criterion 3 lets the core decision itself become an open question.** It says each subsection, the core decision included, "states a decision and the invariant … *or* names the point as an open question with options". The Goal says the proposal "makes the core decision", and the P1 list says "an in-scope item has no decision and no Open-question entry". Together these mean a draft that defers package-vs-eject, confinement or the RC rule to Open questions passes criteria 1–6 and avoids P1. Only the three bullets under "Decision-level points the proposal MUST settle" are hardened, and one of them (source of the version) again allows "or list it as an open question". Suggested revision: exclude the core decision, the confinement invariant and the RC-never-selected invariant from the open-question escape in criterion 3.
- [ ] **There is a decision-level gap: nothing says what would build the PyPI wheel.** The repo root has no `pyproject.toml`; the only one is the Copier template `template/pyproject.toml.jinja`. It contains unrendered `{{ project_slug }}`, `{{ cli_name }}` and `{{ project_license }}` (`:6,9,17`), and the package source lives under `template/src/pdca_harness/`. Item 7's "sdist + wheel from the tag" cannot run on the tree as it is today. The brief lists the names that are baked in, but its MUST-settle list does not include the build root and project metadata the release builds from: a static root `pyproject.toml`, or rendering at release time. Without that, "the core decision cannot work as stated" (P0) is hard to judge. Suggested revision: add "the build source of the published distribution" to the MUST-settle list, or to Open questions with options.
- [ ] **Two parts of the brief overlap on scope.** "Package name and entry point" asks 0009 to "decide … the console script name". But "how a namespaced `cli_name` is provided on the instance side is 0010's concern". `copier.yml:94-97` makes `cli_name` a per-instance answer because instances collide on one global command. So fixing a single wheel-wide script name in 0009 also settles most of 0010's item, and if 0010 later picks per-instance shims, the two drafts can contradict each other (a P1 by the brief's own rule). Suggested revision: state whether 0009 fixes the name (and 0010 must live with it) or only sets the constraint.
- [ ] **One success-criterion detail is easy to break.** Criterion 3's "Instance surface" subsection must refer to "the companion draft 0010". If Do writes that as a relative link to a file that does not exist yet, `lint_docs.py`/`render_site.py --check` fail on a dangling link (criterion 5). And under the Numbering rule, 0009 itself may shift, which can make the reserved "0010" number wrong. Suggested revision: say explicitly that 0010 is referred to by issue (#1201) only, never by a file link.
- [ ] (minor) — **Two facts cannot be checked from the target.** The brief's Motivation cites "#1059, now split into #1195–#1197", and the Design cites "#1079". Neither can be resolved from the target. These are only issue references and do not block Do, but under the brief's own P1 rule ("factual claim … wrong") they should be cited as issue numbers, not as facts about code.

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, and docs lint and link auditing passed on both trees. The bundle verifier returned 77 because the docs-only patch has no behavioral test. `gate-logs/C4-verify.log:10`; T5 Judgment — P1 — Define the trust placed in PyPI owners and maintainers. Their token-based upload rights survive OIDC registration, so the stated workflow-only claim leaves an upload path outside the tested-artifact gate. `docs/design/proposals/draft/0009-installable-package.md:205`, `docs/design/proposals/draft/0009-installable-package.md:358`, `docs/design/proposals/draft/0009-installable-package.md:367`. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

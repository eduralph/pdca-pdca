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

Review draft proposal 0009 for making PyPI installation the pdca-harness default and retaining Copier rendering as an explicit eject path.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the package decisions, assigns the remaining instance decisions to #1201, and specifies how to assess the draft at Check. `brief.md:9`, `brief.md:27`, `brief.md:64`. |
| C2 Reproduction (red pre-fix) | N/A | This is a new design proposal. The pre-fix draft-and-index presence check went red as expected. `brief.md:165`, `docs/design/proposals/README.md:28`. |
| C3 Change | PASS | The patch delivers the two scoped files and puts 0009 immediately after base entry 0007. The companion reference points to #1201. `docs/design/proposals/README.md:28`, `docs/design/proposals/draft/0009-installable-package.md:295`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the design commitments at sign-off — the draft-and-index check went red→green, docs checks passed on both trees, and the behavioral gate exited 77 because the draft ships no test. `gate-logs/C4-verify.log:10`, `brief.md:165`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Require a final artifact that pip can actually install wherever it can install an RC. pip selected an RC with a Python-compatible final whose wheel tag excluded the host. P1 — Apply package confinement to any executable extension loaded by the driver, since the eject rule permits leaf-writable code. `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:97`, `docs/design/proposals/draft/0009-installable-package.md:115`, `docs/design/proposals/draft/0009-installable-package.md:302`. |
| T1 Structure | PASS | The draft has the required metadata and seven template sections, and schedules ADR-0007 supersession for acceptance under ADR-0019. `docs/design/proposals/draft/0009-installable-package.md:2`, `docs/design/proposals/draft/0009-installable-package.md:70`, `docs/design/templates/proposal.md:19`. |
| T2 Shape | PASS | The target lint, renderer, link and ADR scanners, and docs tests passed locally with the workflow-pinned renderer dependencies. Both frozen docs logs show clean lint and link audits. `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:16`, `gate-logs/host-ci-docs.log:15`. |
| T3 Runtime | PASS | The frozen render/update and driver suites passed. The local reruns had an ownership failure reproduced on the base, extra resource warnings in the rendered suite, and no release tags for update coverage. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3881`, `template/tests/test_leaf_sandbox_install.py:1299`. |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit re-runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Make the graduation install wheel-only so it cannot fall back to a source build as root. P1 — Require evidence for the published sdist as well as the wheel, since the listed suites exercise the wheel and the release promises to publish tested artifacts. `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:337`, `docs/design/proposals/draft/0009-installable-package.md:172`, `docs/design/proposals/draft/0009-installable-package.md:212`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether administrator-owned installs are an acceptable Linux default, with macOS and native Windows using best-effort eject — routine package upgrades require administrator access. `docs/design/proposals/draft/0009-installable-package.md:131`, `docs/design/proposals/draft/0009-installable-package.md:157`. |

### Evidence

- Stashed the two-file patch in the disposable target and confirmed that the draft and index entry were absent. Restored the patch and confirmed both were present and that the restored diff matched the supplied patch byte for byte. Lint and render passed with 76 pages on the base and 77 after restoration. On the patched tree, the workflow’s Python checks also passed, with 729 relative links, 16 ADR records and 12 checker tests. The immutability workflow step passed. The pinned docs-render dependency was exercised locally on Python 3.14.4. `.github/workflows/docs-check.yml:35`, `.github/workflows/docs-immutability.yml:283`.
- The production-path scanner passed because it had no test file to inspect. The frozen host docs log shows lint and render only. The local rerun covered the workflow’s additional docs checks. `gate-logs/C5-prod-path.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:46`.
- Checked merged history at the reviewed base by draft and index path. The exact draft path had no commits. None of the 14 closed, unmerged PRs touched either affected path. Open PR #1199 touches the index for 0008. [Closed, unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged), [PR #1199](https://github.com/eduralph/pdca-harness/pull/1199).
- In local dry runs, pip 26.3.1 selected final 1.0 when its wheel matched Linux, and selected 2.0rc1 when final 1.0 offered only a Windows wheel. Both finals declared `Requires-Python: >=3.11`. A separate candidate lookup accepted a source-only release with default format selection and excluded it with wheel-only selection. [pip install options](https://pip.pypa.io/en/stable/cli/pip_install/#options).
- The frozen runtime log shows 61 root tests and 4,079 offline driver tests (5 skipped). The local driver suite ran 4,079 tests (19 skipped) and failed only the real `bwrap` trust check. The sandbox shows the installed directory and copy as UID 65534, while the trust rule checks for UID 0. The base reproduced the same failure. The local Copier render reached the generated driver suite, which encountered that ownership failure and a stderr assertion after Python 3.14 emitted extra resource warnings. The stderr test passed in isolation on both trees. The local update suite exited 77 before running any cases because the disposable Git history has no release tags. The frozen run executed all five update cases. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/src/pdca_harness/leaves.py:678`, `template/tests/test_config_wave_mode.py:93`.
- P2 (deferred to implementation) — Exclude the release under test when reusing the Copier predecessor selection in final-tag CI. The current helper selected v1.0.0 before tagging the test commit and v1.1.0, the commit under test, after tagging it. A same-version run would leave cross-version upgrade coverage unexercised. `tests/test_update_compat.py:55`, `docs/design/proposals/draft/0009-installable-package.md:167`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue_1200 (proposal 0009, installable package)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch changes docs only: one new draft and one index row. I classified severity by the brief's P0–P3 definitions, so only a P0 or P1 finding carries `[impl]`.

**Grounding.** I re-read every `path:line` the draft cites about today's harness on `$PDCA_TARGET`. All of them hold:
- `leaves.py:668-678`, `:693-718`, `:6288-6301` and `:4532-4537`;
- `copier.yml:13` and `:90-97`;
- `pyproject.toml.jinja:1-17`;
- `Makefile:16`, `:53-61` and `:77-78`;
- `install.ps1:1-14`;
- `bootstrap-tools.sh:79-88`;
- `install-leaf-sandbox.sh:36`;
- `render-check.yml:21-22`, `:26` and `:49-61`;
- `test_workflows.py:79-83`;
- `test_update_compat.py:55-69`;
- the ADR-0007, 0008, 0016, 0018 and 0019 lines;
- `10-upgrading-an-instance.md:18`, `:87-101`;
- the triage, welcome, scorecard and triage-priority permission lines. Only those last two request `id-token: write`.

`leaves.py` is 11,797 lines on this base. The index row sits directly after 0007. Both docs gates (`host-ci-docs`, `T2-docs`) pass. The two P1 contradictions carried forward from iteration 1, eject vs confinement and macOS vs release CI, are resolved at `docs/design/proposals/draft/0009-installable-package.md:110-120` and `:143-161`.

## Findings

- NEEDS-HUMAN [impl] — **P1: two decisions contradict each other (item 4's invariant vs the item 1 constraint).**
  - `docs/design/proposals/draft/0009-installable-package.md:97-101` decides that for a package instance, "the code the driver runs is out of the leaves' reach". The same invariant says no directory on the import path may be writable by the leaf user.
  - `:300-303` lowers that bar for extension points: "instance code it makes the driver load is kept from the leaves at least as well as an ejected instance's source is".
  - An ejected instance's source is protected only by the seed denial of the instance root. An unconfined leaf can still write it (`:116-120`, and alternative (d) at `:327-329`).
  - So under the item 1 constraint, a package instance could load instance code that an unconfined leaf can rewrite. Item 4's invariant forbids exactly that. Whether it sits on `sys.path` or is loaded by file, `doctor` would have to either fail it or not check it.
  - Fix: pick one bar and state it in both places. Either:
    - the item 1 constraint requires that loaded instance code meet item 4's package invariant; or
    - item 4 explicitly carves out instance extension code, judges it by the eject rule, and lists that as an accepted residual in Security impact (`:388-393`).

- P2 (deferred to implementation): **the Python floor vs the release matrix.**
  - `:157-159` supports the package "on each Python minor version that suites 2 and 3 run on, from the floor 3.11 to the newest in the release CI".
  - The wheel declares `requires-python = ">=3.11"` (`:275-276`).
  - Today's only CI interpreter is 3.12 (`.github/workflows/render-check.yml:38`).
  - So the decision quietly commits the release matrix to include 3.11. Any interpreter newer than the newest one tested installs the package, but `:163-164` says it is not supported. Consider listing "which minor versions suites 2 and 3 run on" in the Deferred list, so the floor claim isn't read as already true.

- P3 (simplification): the third version-mapping row, "a maintenance tag `vX.Y.Z` cut from `release/X.Y`" (`:221`), has the same tag pattern and output as the first row (`:219`). It is a clarifying note, not a separate mapping, and could be a sentence under the table. The draft is also 464 lines, against the brief's aim of about 300–400.

I found nothing else on either lens: no dangling link, no wrong citation, and no duplicated logic. The Deferred list already carries the `_root_owned_unwritable` reuse (`:446-447`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, docs checks passed on both trees, and the behavioral gate exited 77 because the draft ships no test. `gate-logs/C4-verify.log:10`, `brief.md:165`.
- [ ] C5 Causal adequacy — P1 — Require a final artifact that pip can actually install wherever it can install an RC. pip selected an RC with a Python-compatible final whose wheel tag excluded the host. P1 — Apply package confinement to any executable extension loaded by the driver, since the eject rule permits leaf-writable code. `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:97`, `docs/design/proposals/draft/0009-installable-package.md:115`, `docs/design/proposals/draft/0009-installable-package.md:302`.
- [ ] T5 Judgment — P1 — Make the graduation install wheel-only so it cannot fall back to a source build as root. P1 — Require evidence for the published sdist as well as the wheel, since the listed suites exercise the wheel and the release promises to publish tested artifacts. `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:337`, `docs/design/proposals/draft/0009-installable-package.md:172`, `docs/design/proposals/draft/0009-installable-package.md:212`.
- [ ] Validation — fitness-to-purpose — Decide whether administrator-owned installs are an acceptable Linux default, with macOS and native Windows using best-effort eject — routine package upgrades require administrator access. `docs/design/proposals/draft/0009-installable-package.md:131`, `docs/design/proposals/draft/0009-installable-package.md:157`.
- [ ] **P1: two decisions contradict each other (item 4's invariant vs the item 1 constraint).**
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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, docs checks passed on both trees, and the behavioral gate exited 77 because the draft ships no test. `gate-logs/C4-verify.log:10`, `brief.md:165`.; C5 Causal adequacy — P1 — Require a final artifact that pip can actually install wherever it can install an RC. pip selected an RC with a Python-compatible final whose wheel tag excluded the host. P1 — Apply package confinement to any executable extension loaded by the driver, since the eject rule permits leaf-writable code. `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:97`, `docs/design/proposals/draft/0009-installable-package.md:115`, `docs/design/proposals/draft/0009-installable-package.md:302`.; T5 Judgment — P1 — Make the graduation install wheel-only so it cannot fall back to a source build as root. P1 — Require evidence for the published sdist as well as the wheel, since the listed suites exercise the wheel and the release promises to publish tested artifacts. `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:337`, `docs/design/proposals/draft/0009-installable-package.md:172`, `docs/design/proposals/draft/0009-installable-package.md:212`.; **P1: two decisions contradict each other (item 4's invariant vs the item 1 constraint).**. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

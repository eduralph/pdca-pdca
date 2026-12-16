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

Review of proposal 0009 to make PyPI distribution the pdca-harness default, keep Copier as an explicit eject, and define confinement, support, and release policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The draft has three required decisions with a reviewable success condition, and the companion remains a separate decision for items 1, 2, 3, and 6. `docs/design/proposals/draft/0009-installable-package.md:48`, `docs/design/proposals/draft/0009-installable-package.md:90`, `docs/design/proposals/draft/0009-installable-package.md:247`, `docs/design/proposals/draft/0009-installable-package.md:319`. |
| C2 Reproduction (red pre-fix) | N/A | A new proposal has no pre-existing behavioral symptom to reproduce. The draft and index entry were both absent with the patch stashed. `docs/design/proposals/README.md:28`. |
| C3 Change | PASS | The two-file patch delivers the draft and its index entry within the assigned scope. The draft gives the companion constraints while leaving its design decisions on #1201. `docs/design/proposals/README.md:28`, `docs/design/proposals/draft/0009-installable-package.md:319`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the draft’s design commitments at sign-off — the artifact check went red→green, and docs checks passed on both trees. The behavioral verifier exited 77 because the docs-only patch ships no test of packaging or release behavior. `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | PASS | The installed default removes the requirement to merge regenerated driver code to receive fixes. The explicit eject keeps source ownership available, and the RC rule addresses both initial absence and later loss of an eligible final. The patch adds no runtime capability probe. `docs/design/proposals/draft/0009-installable-package.md:48`, `docs/design/proposals/draft/0009-installable-package.md:247`, `gate-logs/C5-prod-path.log:10`. |
| T1 Structure | PASS | Frontmatter, all seven proposal sections, draft status, and placement after the highest index entry on the reviewed base match the proposal format. `docs/design/templates/proposal.md:1`, `docs/design/proposals/draft/0009-installable-package.md:1`, `docs/design/proposals/README.md:27`. |
| T2 Shape | PASS | The real renderer ran with the workflow’s pinned Python dependencies and audited all 77 patched pages. The base-provided relative-link and ADR checks also passed. `.github/workflows/docs-check.yml:37`, `.github/workflows/docs-check.yml:55`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen Copier and driver suites passed. Locally, the real Bubblewrap test failed identically on base and patch, and the update test lacked release tags. `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3878`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution gate runs its substantive audit at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Require PyPI publishing authorization to be bound to approved release refs by a control outside the workflow. A repository and workflow filename can also match same-repository branch runs, so that identity alone cannot guarantee that uploads passed the release suites. `docs/design/proposals/draft/0009-installable-package.md:206`, `docs/design/proposals/draft/0009-installable-package.md:398`, `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:574`. [PyPI publishing security model](https://docs.pypi.org/trusted-publishers/security-model/#github-actions) |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to adopt the administrator-owned Linux install as the default and accept the window before a file uploaded outside the workflow is detected and removed — this changes who can upgrade the harness and which artifacts a privileged install may consume. `docs/design/proposals/draft/0009-installable-package.md:117`, `docs/design/proposals/draft/0009-installable-package.md:440`, `docs/design/proposals/draft/0009-installable-package.md:475`. |

### Independent evidence

- With the patch stashed, the draft-and-index presence check exited 1. After restoration it exited 0, and a reverse patch check confirmed the supplied patch was restored. Docs lint, rendering with the internal-link audit, and the tracked Markdown link check passed on both trees. The patched tree had 730 relative links and zero broken links. The docs checker and permission-mode suites each passed all six tests. `.github/workflows/docs-check.yml:40`, `.github/workflows/docs-check.yml:46`, `.github/workflows/docs-check.yml:59`.
- The T2 gate logs both show lint and the rendered-site link audit. The independent run also exercised the additional checks listed in the target workflow. `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `.github/workflows/docs-check.yml:46`.
- The frozen T3 log shows the update-compatibility cases executed successfully. The root suite ran 61 tests and the driver suite ran 4,079 with five skips. The local workflow and secret-guard suites passed 12 tests. In the local Copier run, rendering reached the generated driver suite, which had one failure. The sandbox reported the Bubblewrap copy and its directory as owned by `nobody`, and the target requires UID 0. I reran that one test before and after restoring the patch and reproduced the same refusal. The local update suite returned 77 because the disposable copy has no release tags. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `template/src/pdca_harness/leaves.py:668`, `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:246`.
- Checked merged history by path for the exact draft and the index, and checked the file lists of all 14 closed-unmerged PRs against those paths and the draft directory. No competing packaging proposal or rejected change to either path surfaced. Open PR #1199 touches the index for 0008 and leaves this draft’s number available. `docs/design/proposals/README.md:27`. [PR #1199 files](https://github.com/eduralph/pdca-harness/pull/1199/files)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: proposal 0009 (installable package)

Scope: a docs-only patch. It adds `docs/design/proposals/draft/0009-installable-package.md` and one index row in `docs/design/proposals/README.md:28`. For a design draft, my lens covers two things: wrong factual citations, and internal contradictions or overclaims the draft introduces. Reuse and efficiency do not apply. I followed the brief's severity rule: only P0/P1 findings get an `[impl]` tag.

**Result: no P0/P1 findings.** I checked every path:line citation about today's harness against the target, and each one matches what the draft says. The checked citations are:

- `copier.yml:13`, `:90-97`
- `template/pyproject.toml.jinja:1-17`
- ADR-0007 `:13-15`, `:21-22`, `:29-30`; ADR-0008 `:19-22`; ADR-0016 `:27`, `:34-36`; ADR-0018 `:4`, `:30-45`; ADR-0019 `:21-33`
- `leaves.py:664`, `:668-678`, `:693-718`, `:4532-4537`, `:6288-6301`, and its length of 11,797 lines
- `guard.py:56`
- `template/Makefile:16`, `:53-61`, `:77-78`; `install.ps1:1-14`; `bootstrap-tools.sh:79-88`; `install-leaf-sandbox.sh:36`
- `render-check.yml:26`, `:38`, `:49-61`; `tests/test_workflows.py:1-13`, `:79-83`; `tests/test_update_compat.py:55-69` (`--merged HEAD` does return a tag on HEAD itself)
- `scorecard.yml:23` and `triage-priority.yml:87`, which are the only `id-token: write` users
- `0006-…md:510-524`
- `10-quality-risks-glossary.md:20`, `:26-29`, `:46-47`
- `docs/10-upgrading-an-instance.md:18`, `:87-101`; `docs/04-do.md:1220-1222`; `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`

The companion is referred to only through the #1201 issue link. The index row sits directly after the 0007 row. `T2-docs` and the gating `host-ci-docs` both pass.

The advisory notes below are deferred to implementation and carry no tag:

- P2 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:155-156` vs `:149` and `:446`. Item 5 ties eject support to the Python versions that suite 1 runs on, and today that is only 3.12 (`.github/workflows/render-check.yml:38`). The template, however, declares `requires-python = ">=3.11"` (`template/pyproject.toml.jinja:10`), and the draft itself says `:303`. Under the draft's own invariant, a rendered instance on 3.11 becomes formally unsupported. That conflicts with "with today's confinement and support" (`:149`) and "keep working unchanged" (`:446`). Two fixes would work: add 3.11 to suite 1's matrix, or say in Backward compatibility that the eject's support floor is whatever suite 1 runs.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:206-207` claims that the suites "exercise the sdist too" because the wheel is built from it. That proves only that the sdist builds on the release runner, and only for the wheel that runner built. The suites do not test an sdist built on another host. This does no harm under the decided wheel-only default install (`:126-127`). Tightening the wording to "the sdist is the wheel's only build input" would stop the claim from reading wider than its evidence.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:310`. "`doctor` warns when an instance is behind" the newest final means `doctor` now has to read the PyPI index. That is a new network input for a health check. ADR-0008 allows it through `urllib`. The draft does not say whether `doctor` fails open when the index cannot be reached. The rubric's rule is "a gate … fails closed; an optional input degrades with a warning", so this row should be named as the optional, warn-only kind. It could go in the deferred list.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C4 Verification (red→green) — Judge the draft’s design commitments at sign-off — the artifact check went red→green, and docs checks passed on both trees. The behavioral verifier exited 77 because the docs-only patch ships no test of packaging or release behavior. `gate-logs/C4-verify.log:10`.
- [ ] T5 Judgment — P1 — Require PyPI publishing authorization to be bound to approved release refs by a control outside the workflow. A repository and workflow filename can also match same-repository branch runs, so that identity alone cannot guarantee that uploads passed the release suites. `docs/design/proposals/draft/0009-installable-package.md:206`, `docs/design/proposals/draft/0009-installable-package.md:398`, `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:574`. [PyPI publishing security model](https://docs.pypi.org/trusted-publishers/security-model/#github-actions)
- [ ] Validation — fitness-to-purpose — Decide whether to adopt the administrator-owned Linux install as the default and accept the window before a file uploaded outside the workflow is detected and removed — this changes who can upgrade the harness and which artifacts a privileged install may consume. `docs/design/proposals/draft/0009-installable-package.md:117`, `docs/design/proposals/draft/0009-installable-package.md:440`, `docs/design/proposals/draft/0009-installable-package.md:475`.
- [x] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0009-installable-package.md)
- [x] **The numbering fallback runs into the companion's number.** The brief says: "If 0009 is taken on Do's base, take the next free number above it … Never hold." It also hard-codes the companion as "the companion draft 0010 (tracked by #1201)" (criterion 3), and the header says "proposal 0010 (child 2)". The next free number above 0009 is 0010. In that cell Do would file this proposal as 0010, while its "Instance surface" subsection says items 1, 2, 3 and 6 are "specified in the companion draft 0010", which would mean itself. The brief should say how to refer to the companion: by tracking issue #1201 only, with no number, or as "the next number after this one". It should also say whether 0010 is reserved for the companion the way 0008 is reserved for #1199. Today nothing reserves it: the only "0010" on the target is ADR-0010 (`docs/design/adr/README.md:66`), and `docs/design/proposals/draft/` stops at 0006.
- [x] **It is not said whether to link to the companion or only name it.** The companion file does not exist on the target (`docs/design/proposals/draft/` has 0003–0006 only), and it will not exist on Do's base because it is "the next wave". Criterion 3 asks Do to name 0010, and criterion 5 / Falsifiability say a "broken relative link … turns both red". A natural Markdown link such as `[0010](0010-….md)` therefore fails the gating `host-ci-docs` row. That is exactly the out-of-the-clean-path round this leaf exists to prevent. State the rule: refer to the companion by issue link (`#1201`) and plain text, never by a relative file link.
- [x] **#1199 merged before Do's base is a state the Ordering note does not cover.** The note says "Insert the 0009 row after the 0007 row; whichever PR merges second rebases a one-line conflict". That covers #1199 open and #1199 merging after this PR. It does not cover #1199 already merged on Do's base. Then the 0008 row follows the 0007 row (`docs/design/proposals/README.md:22` is the 0007 row today), and "after the 0007 row" taken literally puts 0009 above 0008. Say "insert after the highest-numbered row", or say which of the two the reviewer accepts. The closed-unmerged #1199 cell is covered by "never take it, even if it is still free". If #1199 is renumbered or withdrawn, the brief is silent. That falls under the "Never hold" default and is a minor cell.
- [x] **I could not check the brief against the tracker thread.** The bundle has no `notes.json` and no `sources/`; only `brief.md` is in the sandbox. So these claims rest on the brief alone, and no reviewer can check them against the thread:
- [x] **Criterion 3 lets the core decision itself become an open question.** It says each subsection, the core decision included, "states a decision and the invariant … *or* names the point as an open question with options". The Goal says the proposal "makes the core decision", and the P1 list says "an in-scope item has no decision and no Open-question entry". Together these mean a draft that defers package-vs-eject, confinement or the RC rule to Open questions passes criteria 1–6 and avoids P1. Only the three bullets under "Decision-level points the proposal MUST settle" are hardened, and one of them (source of the version) again allows "or list it as an open question". Suggested revision: exclude the core decision, the confinement invariant and the RC-never-selected invariant from the open-question escape in criterion 3.
- [x] **There is a decision-level gap: nothing says what would build the PyPI wheel.** The repo root has no `pyproject.toml`; the only one is the Copier template `template/pyproject.toml.jinja`. It contains unrendered `{{ project_slug }}`, `{{ cli_name }}` and `{{ project_license }}` (`:6,9,17`), and the package source lives under `template/src/pdca_harness/`. Item 7's "sdist + wheel from the tag" cannot run on the tree as it is today. The brief lists the names that are baked in, but its MUST-settle list does not include the build root and project metadata the release builds from: a static root `pyproject.toml`, or rendering at release time. Without that, "the core decision cannot work as stated" (P0) is hard to judge. Suggested revision: add "the build source of the published distribution" to the MUST-settle list, or to Open questions with options.
- [x] **Two parts of the brief overlap on scope.** "Package name and entry point" asks 0009 to "decide … the console script name". But "how a namespaced `cli_name` is provided on the instance side is 0010's concern". `copier.yml:94-97` makes `cli_name` a per-instance answer because instances collide on one global command. So fixing a single wheel-wide script name in 0009 also settles most of 0010's item, and if 0010 later picks per-instance shims, the two drafts can contradict each other (a P1 by the brief's own rule). Suggested revision: state whether 0009 fixes the name (and 0010 must live with it) or only sets the constraint.
- [x] **One success-criterion detail is easy to break.** Criterion 3's "Instance surface" subsection must refer to "the companion draft 0010". If Do writes that as a relative link to a file that does not exist yet, `lint_docs.py`/`render_site.py --check` fail on a dangling link (criterion 5). And under the Numbering rule, 0009 itself may shift, which can make the reserved "0010" number wrong. Suggested revision: say explicitly that 0010 is referred to by issue (#1201) only, never by a file link.
- [x] (minor) — **Two facts cannot be checked from the target.** The brief's Motivation cites "#1059, now split into #1195–#1197", and the Design cites "#1079". Neither can be resolved from the target. These are only issue references and do not block Do, but under the brief's own P1 rule ("factual claim … wrong") they should be cited as issue numbers, not as facts about code.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C5 Causal adequacy — Decide whether to keep RCs off public PyPI or qualify the guarantee for registry-side removals — the project cannot prevent PyPI from removing the last eligible final, and an isolated pip 26.3.1 dry run selected the RC when the final was absent. `docs/design/proposals/draft/0009-installable-package.md:219`, `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:461`

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Item 4 — install mode is the operator's choice, with tamper detection. Default: a user install (venv / pipx / uv). Opt-in hardened modes: a dedicated service account, or a root-owned install. In every mode the driver and `doctor` detect tampering by checking the installed files against hashes the release workflow records outside PyPI (on the GitHub release); this also closes the window for a file uploaded outside the workflow. `doctor` warns in user mode and fails closed only in the hardened modes or on a hash mismatch. The draft must say plainly that in user mode detection is not prevention: an agent that can write the venv can also change the checker. Rewrite the brief's item-4 invariant and its "a user venv does not meet the invariant" line to match. Item 7 — publishing: bind PyPI trusted publishing to a GitHub environment that only release tags can deploy to (plus maintainer approval), registered in the PyPI trusted publisher, so a branch run of the workflow cannot publish. Release-candidate invariant — narrow the "plain install never picks an RC" guarantee to removals the project controls; state that PyPI-side removal of the last final is outside it. No split — the sizer found no clean seam; keep 0009 as one proposal.
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

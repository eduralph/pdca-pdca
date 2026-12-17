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
     as an open question with options. **Four points must be DECIDED, never deferred to
     Open questions:**
     - the core decision (package by default, explicit eject);
     - item 4's install-mode policy and tamper-detection invariant, as the Design section
       below states them;
     - item 7's publishing authorization: only a release tag can publish, enforced by
       settings outside the workflow;
     - the release-candidate invariant in its narrowed form: a plain `pip install` never
       selects an RC because of anything the project does, and a removal by PyPI itself
       is outside the guarantee.

     Deferring any of the four is a P1. **[re-plan 2026-12-16]**

     **Policy vs mechanism [plan-review 2026-12-16].** A decided point is decided across
     every input state that Design lists for it under "States each decided invariant must
     cover". Deferring *how* a state is detected or reached is mechanism, which is allowed
     and goes under Deferred to implementation. Leaving *what the driver does* in a state
     unsaid counts as deferring the invariant (P1). For any state the draft does not name,
     the default rule is that it **fails closed in the hardened modes and warns in user
     mode**. A state the brief names explicitly overrides that default.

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
     - the release workflow with OIDC trusted publishing and its tag-only GitHub
       environment;
     - the hash record on the GitHub release that tamper detection trusts;
     - package files that live outside the instance.

     For the default user mode it states the residual plainly: detection is not
     prevention. It also states the trust bound of tamper detection **[plan-review
     2026-12-16]**: detection holds against anyone who can put a file on PyPI or in the
     installed tree but cannot change the immutable GitHub release that holds the record.
     A repository administrator, who can change release and environment settings, is a
     trusted party. Deleting the release makes the record absent, which fails closed (see
     Design), so deletion is a denial of service and not a bypass. The draft never claims
     more than that. It does not cite `.oss-scanner/threat_model.md`, which the target does not
     have. No threat-model file is created or edited.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: write draft proposal 0009 and its index row, and nothing else. Out of scope:
  - items 1, 2, 3 and 6 beyond the one-sentence constraints in criterion 3; they belong
    to the companion (#1201);
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - creating the GitHub environment or registering the PyPI name or trusted publisher;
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

Review proposal 0009, which makes the PyPI package the default, retains Copier as an explicit eject path, and defines install trust, release coverage, and publishing policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a decision-level draft for package distribution and reserves instance behavior for #1201, giving Check a clear scope and explicit policy states to assess. `brief.md:24`, `brief.md:57`, `brief.md:118`. |
| C2 Reproduction (red pre-fix) | PASS | The proposal-and-index delivery assertion exited 1 with the patch stashed and 0 after restoration, establishing the pre-change absence of the requested draft. `docs/design/proposals/README.md:28`. |
| C3 Change | PASS | The patch delivers one draft and the index entry immediately after 0007, so this round changes only the proposed policy. `docs/design/proposals/draft/0009-installable-package.md:4`, `docs/design/proposals/README.md:27`, `docs/design/proposals/README.md:28`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the written policies against the brief at sign-off — the local red→green establishes delivery, and the behavioral verifier exited 77 because the docs-only patch ships no test. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | PASS | A hardened CI install can qualify on the approved run’s own wheel before upload, while an operator install still needs a published record of established origin. This resolves the prior eligibility deadlock without weakening the operator trust rule. `docs/design/proposals/draft/0009-installable-package.md:135`, `docs/design/proposals/draft/0009-installable-package.md:146`, `docs/design/proposals/draft/0009-installable-package.md:158`. |
| T1 Structure | PASS | The draft has the template’s lifecycle metadata and sections, with companion scope and ADR supersession explicit for acceptance. `docs/design/templates/proposal.md:19`, `docs/design/proposals/draft/0009-installable-package.md:4`, `docs/design/proposals/draft/0009-installable-package.md:63`, `docs/design/proposals/draft/0009-installable-package.md:348`. |
| T2 Shape | PASS | Local lint, site rendering, tracked-link audit and immutability checks passed, and both frozen docs logs show a clean render and link audit. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:15`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | Existing runtime coverage supports the docs change. The frozen run completed 61 root and 4,079 offline driver tests with five driver skips, and focused local workflow, secret-guard and doctor suites passed. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878`, `gate-logs/T3-suite.log:3880`. |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit re-runs at publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 Set a reachable graduation requirement for successful operator verification — suite 2 must cover every item 4 state before the workflow may publish the record that a successful operator check requires. `docs/design/proposals/draft/0009-installable-package.md:135`, `docs/design/proposals/draft/0009-installable-package.md:259`, `docs/design/proposals/draft/0009-installable-package.md:403`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the default user install, opt-in hardened modes, fail-closed record policy, and retained Copier path give operators the upgrade, availability, and confinement tradeoffs the project wants. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:170`. |

### Evidence

- The target matches the patch on the brief’s `3192c44` base. Lint and render passed on both trees, producing 76 base pages and 77 patched pages. In a separate scratch copy the linter rejected an Obsidian wikilink and the rendered link audit rejected a missing relative target. The patched tracked-file audit found 729 relative links with zero broken. The renderer dependencies were exercised locally. `brief.md:265`, `brief.md:244`, `.github/workflows/docs-check.yml:37`, `.github/workflows/docs-check.yml:59`.
- C5’s frozen scanner found no added test, so its successful exit supplies no causal evidence. The patch changes prose only. The disposable target has one synthetic base commit and no release tags, so the local update-compat selection exited 77. The frozen log shows the update tests executing successfully on the gate worktree. The local Copier render reached the generated driver suite, which failed one host-dependent check. The sandbox exposes the installed bubblewrap copy and its directory as UID 65534, so the existing rule requiring UID 0 refused them. The same test exited 1 on the stashed base and on the restored patch. The frozen render-and-run test passed. `template/src/pdca_harness/leaves.py:668`, `template/tests/test_leaf_sandbox_install.py:1295`, `gate-logs/T3-suite.log:39`. `gate-logs/C5-prod-path.log:10`, `tests/test_update_compat.py:55`, `gate-logs/T3-suite.log:78`.
- Checked merged history through `3192c44` for both changed paths and scanned all 14 closed-unmerged PR file lists. No merged commit touched the exact draft path, the index history had no packaging proposal, and none of the closed-unmerged PRs touched either changed path. Open PR #1199 adds 0008 and shares the index. The earlier drafts cited in the brief are acknowledged prior art. `brief.md:270`, `docs/design/proposals/README.md:28`. [Index history](https://github.com/eduralph/pdca-harness/commits/3192c4459d3a029aed0393794237799299714af1/docs/design/proposals/README.md), [closed PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged), [PR #1199 files](https://github.com/eduralph/pdca-harness/pull/1199/files).

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: #1200, draft proposal 0009 (docs only)

Scope: `patch.diff` adds `docs/design/proposals/draft/0009-installable-package.md` (new, 597 lines) and one index row in `docs/design/proposals/README.md`. There is no code, so the correctness lens covers two things: whether each cited path:line on the target matches what the draft says, and whether the draft's decided rules contradict each other. The gates agree with what I found: `host-ci-docs` and `T2-docs` pass, and C4 exits 77 as the brief expects for a docs-only patch.

## Findings

I found no P0 or P1 defects, so this report has no `NEEDS-HUMAN` bullet.

- **Citations checked and correct on the target.** About 40 of the draft's path:line citations match the target source:
  - copier and template: `copier.yml:13`, `:90-97`; `template/pyproject.toml.jinja:6-17`; `template/Makefile:16`, `:24`, `:53-61`, `:77`; `template/scripts/install.ps1:1-14`; `template/scripts/bootstrap-tools.sh:79-88`; `template/scripts/install-leaf-sandbox.sh:36`
  - driver source: `template/src/pdca_harness/leaves.py:668-670`, `:693-718`, `:4532-4537`, `:6288-6301` (the file is 11,797 lines, as the draft says); `template/src/pdca_harness/guard.py:56`; `template/src/pdca_harness/doctor.py:38`
  - workflows and tests: `.github/workflows/render-check.yml:26`, `:38`, `:49-61`; the only `id-token: write` lines are `scorecard.yml:23` and `triage-priority.yml:87`; `tests/test_workflows.py:1-13`, `:79-83`; `tests/test_update_compat.py:55-69` (the `--merged HEAD` behaviour is described correctly)
  - ADRs and proposals: ADR-0007 `:14-15`, `:21-22`, `:29-30`; ADR-0008 `:19-22`; ADR-0016 `:27`, `:34-36`; ADR-0018 `:4`, `:36-38`; ADR-0019 `:21-33`; draft 0006 `:526-529`, `:559-561`, `:567-570`, `:572-580`
  - docs: `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`; `docs/01-render-and-integrate.md:506`; `docs/10-upgrading-an-instance.md:18`, `:87-96`; `docs/design/proposals/README.md:14-15`, `:26`
- **The decided rules do not contradict each other.** I traced the states the draft decides, `docs/design/proposals/draft/0009-installable-package.md:140-186`:
  - The hardened-declaration precedence at `:180-183` settles the round-5 conflict: a locally built wheel installed root-owned now fails.
  - The rule that the approved run's own wheel counts as a release source (`:164-169`) settles the round-6 conflict over suite 2 needing a published wheel before the upload. It agrees with item 7's order at `:277-280`, where the record job runs, then the suites, then the publish job.
  - The rule that "existence of a release never establishes origin" (`:158-163`) agrees with Security impact at `:476-480`.
- P3 (citation precision, deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:499` cites `10-quality-risks-glossary.md:46-47` for "a leaf nothing confines can still rewrite … `pdca.toml`". Only `:46` (R10, "interactive leaves have none") supports that. `:47` is R11, evidence provenance, which is related but not the same claim. Line `:136` of the draft already cites `:46` correctly.
- P3 (brief conformance, deferred): the draft is 597 lines (`docs/design/proposals/draft/0009-installable-package.md:1-597`). The brief's design-depth rule asks for about 300–400 and expected this version to come out shorter than v4's ~510. The extra length is mostly mechanism-adjacent detail about which release-workflow job holds which credential (`:250-284`, `:452-467`). That is a judgment for the human on how deep the design should go. It is not a correctness defect, and under the brief's severity rule it does not trigger a rebuild.
- **Reuse and simplification:** none in scope. The draft already defers reusing `_root_owned_unwritable` (`:560-562`) and draft 0006's settings auditor (`:598-600`) to implementation instead of re-specifying them. The index row at `docs/design/proposals/README.md:28` follows the 0006 row's format, sits directly after the 0007 row (the highest number on base), and uses the same number, 0009, as the file name.

The diff is otherwise clean on both lenses.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C4 Verification (red→green) — Judge the written policies against the brief at sign-off — the local red→green establishes delivery, and the behavioral verifier exited 77 because the docs-only patch ships no test. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.
- [x] T5 Judgment — P1 Set a reachable graduation requirement for successful operator verification — suite 2 must cover every item 4 state before the workflow may publish the record that a successful operator check requires. `docs/design/proposals/draft/0009-installable-package.md:135`, `docs/design/proposals/draft/0009-installable-package.md:259`, `docs/design/proposals/draft/0009-installable-package.md:403`.
- [x] Validation — fitness-to-purpose — Decide whether the default user install, opt-in hardened modes, fail-closed record policy, and retained Copier path give operators the upgrade, availability, and confinement tradeoffs the project wants. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:170`.
- [x] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0009-installable-package.md)
- [x] **No default rule where the Open-questions fallback meets the four DECIDED points.**
- [x] **Hash-record state beyond "mismatch" is unsaid (item 4's DECIDED tamper invariant).**
- [x] **Install source vs the release hash record: only the PyPI wheel and the eject are covered.**
- [x] **Install mode "cannot be determined" has no rule.**
- [x] **Narrowed RC invariant: "first-ever release is an RC" is listed as deferred, but it is a cell of a DECIDED invariant.**
- [x] **The narrowed RC invariant is DECIDED, but the one case that can break it is filed as mechanism.** The brief makes the invariant a must-decide point: "nothing the project does, whether an upload, a yank or a deletion, ever leaves a release candidate as what a plain `pip install` selects". It also rejects the alternative "keeping RCs off public PyPI". But it lists "an initial RC must not reach plain installs" under *Deferred to implementation → Release and CI*. On a name with no final release, pip installs a pre-release when that is the only version available. So publishing a first RC would be the project's own action, and it would break the decided invariant. The same goes for a project yank of the only non-yanked final. Whether the first publication on the name must be a final, and whether the project may ever yank the last final, are policy decisions the invariant depends on, not mechanism. If the draft leaves them in the deferred list, a Check reviewer can fairly call the invariant "provably unenforceable as stated" (P1). Suggestion: move both to the decided RC subsection as constraints, and keep only the fixture/check shape deferred.
- [x] **The trust anchor for tamper detection is left open, yet the brief has the draft claim detection "closes at first use".** Brief, Item 4: a file uploaded to PyPI outside the workflow "cannot match the release's record, so the 'window …' that v4 had to accept closes at first use". The deferred list then leaves open "whether the record is covered by an attestation or signature", and the brief never decides that the release carrying the record is immutable. The peer the brief cites says a mutable release's assets can be replaced by anyone with `Contents: write` (`0006-least-privilege-agent-identity.md:560-564`). It also says downloads are trusted "through the attestation, not the notes" (`:567-570`). And 0006 is itself only a draft (`proposals/README.md:26`), so its immutable-release regime cannot be assumed to be in force. As stated, the invariant holds only against an actor who has PyPI credentials and no repository write. Suggestion: either DECIDE that the hash record lives on an immutable, tag-created release, or have the brief require the draft to bound the "closes at first use" claim to that threat. Otherwise this is a supply-chain overclaim, which the brief itself says is still a P1.
- [x] **"Fails closed in every mode" has no decided behaviour for a missing record.** The brief decides that a *mismatch* fails closed (Item 4). It defers "what happens offline" and the choice between fetching the record per check and storing it beside the package. In the same deferred list, the v4 P3 sets the precedent that a PyPI-index read "warns and fails open when the index cannot be reached". If Do carries that fail-open stance over to the hash record, which is an easy reading, anyone who can block the GitHub fetch can bypass tamper detection. That contradicts the decided "every mode, fail closed". Suggestion: state the invariant for "record unavailable" (fail closed, or an explicitly accepted residual), and keep only the fetch and storage mechanism deferred.
- [x] **The tracker record does not carry the re-plan decisions the brief relies on.** `notes.json` is #1200's body, and it still states the pre-re-plan plan:
- [x] C5 Causal adequacy — Decide whether to keep RCs off public PyPI or qualify the guarantee for registry-side removals — the project cannot prevent PyPI from removing the last eligible final, and an isolated pip 26.3.1 dry run selected the RC when the final was absent. `docs/design/proposals/draft/0009-installable-package.md:219`, `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:461`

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
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- issue_1200: graduation criterion `0009-installable-package.md:403` can't be met for the operator happy path (suite 2 runs before the record is published) — add a post-first-final "operator PyPI install verifies against published record and passes" bullet in the draft PR.
- issue_1200: draft is 597 lines vs the brief's ~300–400 target (extra is release-workflow credential detail `:250-284`, `:452-467`); P3 citation `:499` should cite `10-quality-risks-glossary.md:46` only.
- issue_1200: update GitHub #1200 body to the post-re-plan plan (notes.json still states the pre-re-plan scope).

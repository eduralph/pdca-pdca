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

Review draft proposal 0009, which makes the PyPI package the default distribution and keeps Copier rendering as an explicit eject.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the draft, its required policy decisions, the companion boundary and the evidence expected at sign-off. `brief.md:24`, `brief.md:57`, `brief.md:98`. |
| C2 Reproduction (red pre-fix) | N/A | This is a new design document. With the patch stashed, the assertion for the proposal and its index entry exited 1. `docs/design/proposals/README.md:28`. |
| C3 Change | PASS | The change fits the two-file scope, using a draft and one index entry after the highest number on the review base. `docs/design/proposals/draft/0009-installable-package.md:4`, `docs/design/proposals/README.md:28`. |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the written design against the brief at sign-off — the delivery assertion passed after restoration and the behavioral verifier exited 77 for the docs-only patch. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 Define the install-source verdict for the approved release wheel in CI before upload — the hardened modes require a published PyPI wheel, but PyPI upload waits for those same modes to pass suite 2. `docs/design/proposals/draft/0009-installable-package.md:139`, `docs/design/proposals/draft/0009-installable-package.md:147`, `docs/design/proposals/draft/0009-installable-package.md:193`, `docs/design/proposals/draft/0009-installable-package.md:220`. |
| T1 Structure | PASS | The draft has the requested metadata and all seven template sections. It identifies the future ADR supersession and hands the instance decisions to #1201 by issue link. `docs/design/templates/proposal.md:19`, `docs/design/proposals/draft/0009-installable-package.md:63`, `docs/design/proposals/draft/0009-installable-package.md:326`. |
| T2 Shape | PASS | The docs lint, rendered-site link audit and base-loaded checkers passed independently, including 729 relative links with zero broken. `.github/workflows/docs-check.yml:37`, `.github/workflows/docs-check.yml:59`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:14`. |
| T3 Runtime | PASS | The frozen run passed 61 root cases and 4,079 driver cases with five skips. The local runtime failure reproduced on the base and concerns the host’s Bubblewrap ownership. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1299`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred its substantive audit to publish. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | PASS | The carry-forward rules give unproven record origin and declared hardened installs from local sources explicit refused outcomes, and the sdist has a single graduation standard. `docs/design/proposals/draft/0009-installable-package.md:129`, `docs/design/proposals/draft/0009-installable-package.md:147`, `docs/design/proposals/draft/0009-installable-package.md:376`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether operator-managed upgrades with the writable-checker residual are the right default for this project — operators who need prevention must choose a hardened install. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:437`. |

### C5 finding

For the first final release, take the exact wheel from the approved run before its PyPI upload. Even with an authenticated hash record on an immutable GitHub release, the wheel is still unpublished on PyPI. Item 4 refuses that source under a hardened declaration. Suite 2 requires a hardened pass, and the publishing rule requires suite 2 to pass before uploading. The deferred CI entry names the built wheel and its hash record as inputs. The design still owes a verdict for that pre-upload state that preserves the refusal for an ordinary locally built wheel. `docs/design/proposals/draft/0009-installable-package.md:139`, `docs/design/proposals/draft/0009-installable-package.md:193`, `docs/design/proposals/draft/0009-installable-package.md:220`, `docs/design/proposals/draft/0009-installable-package.md:539`.

### Evidence

- Docs lint and site audit passed before and after the patch, rendering 76 and 77 pages respectively. The proposal and index assertion went from exit 1 to 0. I reran the patched docs workflow checks using Python 3.12 and the workflow's pinned renderer dependencies. The production-path gate found no added test to inspect. `.github/workflows/docs-check.yml:35`, `gate-logs/C5-prod-path.log:10`.
- The local driver suite and Copier-rendered slice each failed only the installed Bubblewrap check. The sandbox directory and copy both reported UID 65534, while the trust rule requires UID 0. I reran that case with the patch stashed and again after restoration, with the same failure. The disposable checkout also has no release tags, so the local update cases skipped. The frozen runtime run shows the tagged compatibility cases executing and passing. `template/src/pdca_harness/leaves.py:668`, `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:243`, `gate-logs/T3-suite.log:83`.
- I checked merged history through base `3192c44` for the index, the draft path and its directory. I found no earlier packaging proposal. I checked the file lists for all 14 closed-unmerged PRs. Neither affected file appeared. Open PR #1199 owns 0008 and touches the index, as the brief records. `docs/design/proposals/README.md:27`, `brief.md:270`. [PR #1199](https://github.com/eduralph/pdca-harness/pull/1199/files)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — proposal 0009 (installable package)

Scope: `patch.diff` is docs only. It adds `docs/design/proposals/draft/0009-installable-package.md` (564 lines) and one row in the `docs/design/proposals/README.md` index. My lens is correctness bugs the patch introduces plus reuse and simplification. For a design draft, that means wrong claims at cited path:line, broken links or structure, and contradictions between decided rules. I checked everything against the patched working tree at `$PDCA_TARGET` (base `3192c44`).

## Findings

None of these is P0 or P1, so none is tagged `NEEDS-HUMAN`. The brief (Review severity) says P2/P3 findings are advisory and do not trigger a rebuild.

- **P2 (deferred to implementation): one of the deferred options for proving where the hash record came from conflicts with a decided rule.** At `docs/design/proposals/draft/0009-installable-package.md:217-218` the draft decides that "Only its publishing job holds `id-token: write`". At `:221-222` that job uploads only after every suite has passed. Suite 2 has to show "a verified hardened install passes" (`:193-195`, `:381-382`). That needs a record whose origin is already proven before publication, which the draft itself notes at `:540-541`. The first option at `:519-522` is a build-provenance attestation, made with `actions/attest-build-provenance` as in 0006 `:520-521`. That action also needs `id-token: write`. So the attestation could only be made in the publishing job, which runs after suite 2, and suite 2's positive case could never pass. The signature option (`:523-524`) has no such conflict. Suggest the implementation slice records this limit beside the option at `:519-522` (attest in another job inside the release environment, or relax the `:217` rule for that job), so the option is not chosen and only then found to be unworkable.
- **P3: length.** The brief asks for "about 300–400 lines" and expected the simpler item 4 to bring the draft below v4's ~510. This draft is 564 lines (`docs/design/proposals/draft/0009-installable-package.md:1-564`). The "Deferred to implementation" list (`:496-564`) and the Security impact section (`:395-462`) account for most of the excess. This is a conformance nit, not a correctness defect.

## Verified clean

- **Citations:** I checked every target path:line the draft cites, and each says what the draft claims:
  - `copier.yml:13`, `:90-97`
  - `template/pyproject.toml.jinja:6,7,9,10,14,17`
  - `leaves.py:668-678`, `:693-718`, `:4532-4537`, `:6288-6301`
  - `guard.py:56`
  - `doctor.py:38`
  - `bootstrap-tools.sh:79-88`
  - `template/Makefile:16,24,53-61,77`
  - `install.ps1:1-14`
  - `install-leaf-sandbox.sh:36`
  - `render-check.yml:26,38,49-61`
  - `tests/test_workflows.py:1-13,79-83`
  - `tests/test_update_compat.py:55-69`, which confirms the self-update hazard in its `--merged HEAD` claim
  - `scorecard.yml:23`, `triage-priority.yml:87` (neither uses an `environment:`)
  - ADR-0007 `:14-15,21-22,29-30`, ADR-0008 `:19-22`, ADR-0016 `:27,34-36`, ADR-0018 `:4,36-38`, ADR-0019 `:21-33`
  - draft 0006 `:510-511,526-529,559-561,567-570,572-580`
  - `10-quality-risks-glossary.md:20,26-29,46-47`
  - `08-crosscutting-concepts.md:160-161`
  - `docs/04-do.md:1220-1222`, `docs/05-check.md:1039-1040`, `docs/03-plan.md:622-623`, `docs/10-upgrading-an-instance.md:18,87-96`, `docs/01-render-and-integrate.md:506`
- **Structure and links:**
  - The frontmatter matches 0006's shape.
  - The relative links (`../../adr/…`, `../../architecture/…`, `0006-…md`) resolve.
  - The companion is referenced only as the #1201 issue link.
  - The index row sits directly after the 0007 row, the highest on the base.
  - The `T2-docs` and `host-ci-docs` gates pass.
- **Reuse:** the draft defers to existing helpers rather than redefining them: it reuses `_root_owned_unwritable` (`:512`) and the builder's `_fenced` bundle-root fence (`:505-507`). I found no duplicated logic.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the written design against the brief at sign-off — the delivery assertion passed after restoration and the behavioral verifier exited 77 for the docs-only patch. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.
- [ ] C5 Causal adequacy — P1 Define the install-source verdict for the approved release wheel in CI before upload — the hardened modes require a published PyPI wheel, but PyPI upload waits for those same modes to pass suite 2. `docs/design/proposals/draft/0009-installable-package.md:139`, `docs/design/proposals/draft/0009-installable-package.md:147`, `docs/design/proposals/draft/0009-installable-package.md:193`, `docs/design/proposals/draft/0009-installable-package.md:220`.
- [ ] Validation — fitness-to-purpose — Decide whether operator-managed upgrades with the writable-checker residual are the right default for this project — operators who need prevention must choose a hardened install. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:437`.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0009-installable-package.md)
- [ ] **No default rule where the Open-questions fallback meets the four DECIDED points.**
- [ ] **Hash-record state beyond "mismatch" is unsaid (item 4's DECIDED tamper invariant).**
- [ ] **Install source vs the release hash record: only the PyPI wheel and the eject are covered.**
- [ ] **Install mode "cannot be determined" has no rule.**
- [ ] **Narrowed RC invariant: "first-ever release is an RC" is listed as deferred, but it is a cell of a DECIDED invariant.**
- [ ] **The narrowed RC invariant is DECIDED, but the one case that can break it is filed as mechanism.** The brief makes the invariant a must-decide point: "nothing the project does, whether an upload, a yank or a deletion, ever leaves a release candidate as what a plain `pip install` selects". It also rejects the alternative "keeping RCs off public PyPI". But it lists "an initial RC must not reach plain installs" under *Deferred to implementation → Release and CI*. On a name with no final release, pip installs a pre-release when that is the only version available. So publishing a first RC would be the project's own action, and it would break the decided invariant. The same goes for a project yank of the only non-yanked final. Whether the first publication on the name must be a final, and whether the project may ever yank the last final, are policy decisions the invariant depends on, not mechanism. If the draft leaves them in the deferred list, a Check reviewer can fairly call the invariant "provably unenforceable as stated" (P1). Suggestion: move both to the decided RC subsection as constraints, and keep only the fixture/check shape deferred.
- [ ] **The trust anchor for tamper detection is left open, yet the brief has the draft claim detection "closes at first use".** Brief, Item 4: a file uploaded to PyPI outside the workflow "cannot match the release's record, so the 'window …' that v4 had to accept closes at first use". The deferred list then leaves open "whether the record is covered by an attestation or signature", and the brief never decides that the release carrying the record is immutable. The peer the brief cites says a mutable release's assets can be replaced by anyone with `Contents: write` (`0006-least-privilege-agent-identity.md:560-564`). It also says downloads are trusted "through the attestation, not the notes" (`:567-570`). And 0006 is itself only a draft (`proposals/README.md:26`), so its immutable-release regime cannot be assumed to be in force. As stated, the invariant holds only against an actor who has PyPI credentials and no repository write. Suggestion: either DECIDE that the hash record lives on an immutable, tag-created release, or have the brief require the draft to bound the "closes at first use" claim to that threat. Otherwise this is a supply-chain overclaim, which the brief itself says is still a P1.
- [ ] **"Fails closed in every mode" has no decided behaviour for a missing record.** The brief decides that a *mismatch* fails closed (Item 4). It defers "what happens offline" and the choice between fetching the record per check and storing it beside the package. In the same deferred list, the v4 P3 sets the precedent that a PyPI-index read "warns and fails open when the index cannot be reached". If Do carries that fail-open stance over to the hash record, which is an easy reading, anyone who can block the GitHub fetch can bypass tamper detection. That contradicts the decided "every mode, fail closed". Suggestion: state the invariant for "record unavailable" (fail closed, or an explicitly accepted residual), and keep only the fetch and storage mechanism deferred.
- [ ] **The tracker record does not carry the re-plan decisions the brief relies on.** `notes.json` is #1200's body, and it still states the pre-re-plan plan:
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
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 5): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the written design against the brief at sign-off — the delivery assertion passed after restoration and the behavioral verifier exited 77 for the docs-only patch. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 Define the install-source verdict for the approved release wheel in CI before upload — the hardened modes require a published PyPI wheel, but PyPI upload waits for those same modes to pass suite 2. `docs/design/proposals/draft/0009-installable-package.md:139`, `docs/design/proposals/draft/0009-installable-package.md:147`, `docs/design/proposals/draft/0009-installable-package.md:193`, `docs/design/proposals/draft/0009-installable-package.md:220`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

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

Review of draft proposal 0009 to make PyPI distribution the default and keep Copier rendering as an explicit eject.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a determinate scope and defines which install-mode, publishing, and release-candidate decisions the draft must settle. `brief.md:24`, `brief.md:57`, `brief.md:118` |
| C2 Reproduction (red pre-fix) | N/A | A new design proposal has no pre-fix behavioral failure to reproduce. The pre-patch documentation checks passed, and the C4 gate confirms the diff contains only documentation. `gate-logs/C4-verify.log:10` |
| C3 Change | PASS | The patch delivers one draft and its index row. It keeps implementation and the companion's instance design outside this cycle. `docs/design/proposals/README.md:28`, `docs/design/proposals/draft/0009-installable-package.md:312` |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the written design against the brief — the C4 verifier exited 77 because the docs-only patch ships no behavioral test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 Define the fail-closed outcome when the hash record's origin in the approved tag workflow cannot be established — the exception for anyone who can create a release lets an immutable record enter the trust boundary without that approval. `docs/design/proposals/draft/0009-installable-package.md:129`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:407` |
| T1 Structure | PASS | The draft has the required frontmatter, seven template sections, and design subsections. Its matching index row follows the highest number on the reviewed base. `docs/design/templates/proposal.md:1`, `docs/design/proposals/draft/0009-installable-package.md:1`, `docs/design/proposals/README.md:27` |
| T2 Shape | PASS | Lint, site render, link and ADR audits, and both docs test suites passed on the applied patch with CI's Python 3.12 and pinned renderer dependencies. The renderer and tracked-link checker each rejected a deliberately broken proposal link and passed after restoration. `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10` |
| T3 Runtime | PASS | The frozen run passed 61 root tests, including previous-release update compatibility, and completed the 4,079-test offline suite with five skips. The local update check lacked release tags, and the offline rerun reproduced a host-specific bwrap failure on both trees. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3890` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The gate deferred the audit to its required publish rerun. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 Set one sdist graduation requirement — the draft requires both published files to have been installed by the suites while explicitly deferring whether the sdist is installed. This changes the evidence required before the first release can graduate. `docs/design/proposals/draft/0009-installable-package.md:362`, `docs/design/proposals/draft/0009-installable-package.md:523` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether user-owned installs with detection, opt-in hardened modes, and the tag-only release process fit the intended operators — those choices determine upgrade effort and which installs can prevent a leaf from rewriting driver code. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:417` |

The production-path gate found no added test (`gate-logs/C5-prod-path.log:10`). GitHub allows repository writers to create releases. Immutability locks the tag and assets after publication. The release environment screens the workflow's publishing job, so the draft needs a policy for accepting a record whose creation cannot be tied to that job. [Managing releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository), [Immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [Deployment protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#deployment-protection-rules)

The affected-path prior-art check found 12 commits for the proposal index and zero for the draft at base `3192c44`. None of the 14 closed, unmerged PRs touched either path. Open PR #1199 adds 0008 at the same index position, the overlap anticipated in the brief. `docs/design/proposals/README.md:27`, `brief.md:113` [Index history](https://github.com/eduralph/pdca-harness/commits/3192c4459d3a029aed0393794237799299714af1/docs/design/proposals/README.md), [PR #1199](https://github.com/eduralph/pdca-harness/pull/1199/files)

The local offline suite and the suite run from a fresh Copier render each had one failure. Both rejected the host's sandbox-bin copy of bwrap. The installed copy has UID 65534 in this sandbox, and the rule requires UID 0. The same test failed identically on the pre-patch tree. The local update-compat check exited 77 because the disposable repository has no release tags. `template/tests/test_leaf_sandbox_install.py:1293`, `template/src/pdca_harness/leaves.py:668`, `tests/test_update_compat.py:55`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue #1200, draft proposal 0009 (docs only)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch is
docs only: one new draft and one index row. "Correctness" here means (a) whether each cited
`path:line` fact about today's harness holds on the target, and (b) whether two decided
rules in the draft give different verdicts for the same state. I graded findings with the
brief's severity rules: only a P0/P1 finding carries `[impl]`.

**Citations checked and correct on the target (`3192c44`).** Each of these matches what the
draft says:
- `leaves.py:668-670` (the "Any error ⇒ False" docstring), `:693-718`, `:4532-4537` and
  `:6288-6301`
- `doctor.py:38` (`--strict`) and `guard.py:56`
- `template/pyproject.toml.jinja:6,7,9,10,14,17`
- `copier.yml:13,90-97`
- `render-check.yml:26,38,49-61`
- `template/Makefile:16,24,53-61,77`
- `bootstrap-tools.sh:79-88`, `install.ps1:1-14` and `install-leaf-sandbox.sh:36`
- `test_workflows.py:1-13,79-83`
- `test_update_compat.py:55-69`: `--merged HEAD` does return HEAD's own tag
- `scorecard.yml:23` and `triage-priority.yml:87`: the only two `id-token: write`
  workflows, and neither uses an `environment`
- the ADR-0007/0008/0016/0018/0019 line ranges
- `0006-…md:559-561,567-570,572-580`
- `10-quality-risks-glossary.md:20,26-29,46`
- `03-plan.md:622-623`, `04-do.md:1220-1222`, `05-check.md:1039-1040`,
  `10-upgrading-an-instance.md:18,87-96` and `act.md.jinja:37-42`
- the index row at `docs/design/proposals/README.md:26`

I found no wrong factual claim. The T2-docs and host-ci-docs gates pass, so no link
dangles.

## Findings

- NEEDS-HUMAN [impl] — **P1 (two decided rules contradict for one state).** Take a
  declared hardened install whose source is not the published wheel, for example a wheel
  built locally and installed root-owned. Two rules in the draft give it different verdicts:
  - "Install source" (`docs/design/proposals/draft/0009-installable-package.md:135-140`)
    treats any non-release source "as an eject … with an unverified-source WARN row".
  - "Install mode" (`:141-147`), together with "Both take the published wheel only"
    (`:86-87`), says a declared hardened mode that `doctor` cannot verify "fails and is
    never quietly downgraded to the warning".

  So the same state gets WARN under one rule and FAIL under the other. The brief's "Policy
  vs mechanism" rule (brief criterion 3) treats leaving a state's behaviour unclear like a
  deferral. The fix is one sentence of precedence, most likely "a hardened declaration
  overrides the eject treatment: a non-release source under a hardened declaration fails".
  That would also match the draft's own "Any other state" default at `:148`.

- P2 (deferred to implementation) — the release workflow has an ordering gap.
  - Suite 2 must show "a verified hardened install passes" and that a mismatch stops the
    driver, against "the release's wheel" (`:185-187`, `:366-368`).
  - Publishing waits until every suite has passed (`:212-214`).
  - The hash record only exists once the tag-bound workflow writes it onto the immutable
    release (`:227-231`).
  - Under the Install-source rule (`:135-140`), a wheel the workflow built itself that has
    no record yet is treated as an eject.

  So before publication, suite 2 cannot run tamper detection on the real record unless the
  record is attached to a draft release, or staged some other way, before the suites run.
  The deferred entry "Candidate CI needs inputs that exist when it runs" (`:509-510`) only
  partly covers this; naming the hash record there would make it complete. This is
  mechanism, so it is not for this cycle.

- P3 — one graduation criterion cannot be checked. "No PyPI collaborator holds an upload
  token" (`:365`) is something the project cannot observe: PyPI does not show one user's
  API tokens to another. A policy that collaborators hold none, plus a check of the
  collaborator list, is the checkable form.

- P3 — the draft is 530 lines (`:1-530`). The brief aims for about 300–400 and expected the
  simpler item 4 to come in under v4's ~510. Candidates to trim:
  - the long trust-anchor and residual paragraphs under Security impact (`:379-442`)
    partly repeat Item 4 (`:120-148`);
  - Backward compatibility (`:444-457`) repeats the Install-source and Fitness text.

  This is the brief's aim, not a rule.

- P3 (cosmetic) — `:104` runs to 114 columns against the file's roughly 92-column wrap.
  The rewrap was missed where "(item 1)." was inserted. Lint passes.

No reuse or efficiency findings apply: the patch has no code. The draft already sends the
reuse of `_root_owned_unwritable` to Deferred to implementation (`:488-490`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the written design against the brief — the C4 verifier exited 77 because the docs-only patch ships no behavioral test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`
- [ ] C5 Causal adequacy — P1 Define the fail-closed outcome when the hash record's origin in the approved tag workflow cannot be established — the exception for anyone who can create a release lets an immutable record enter the trust boundary without that approval. `docs/design/proposals/draft/0009-installable-package.md:129`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:407`
- [ ] T5 Judgment — P1 Set one sdist graduation requirement — the draft requires both published files to have been installed by the suites while explicitly deferring whether the sdist is installed. This changes the evidence required before the first release can graduate. `docs/design/proposals/draft/0009-installable-package.md:362`, `docs/design/proposals/draft/0009-installable-package.md:523`
- [ ] Validation — fitness-to-purpose — Decide whether user-owned installs with detection, opt-in hardened modes, and the tag-only release process fit the intended operators — those choices determine upgrade effort and which installs can prevent a leaf from rewriting driver code. `docs/design/proposals/draft/0009-installable-package.md:83`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:417`
- [ ] **P1 (two decided rules contradict for one state).** Take a declared hardened install whose source is not the published wheel, for example a wheel built locally and installed root-owned. Two rules in the draft give it different verdicts:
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
- Iteration delta (if iterating): Auto-iterate (round 4): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the written design against the brief — the C4 verifier exited 77 because the docs-only patch ships no behavioral test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`; C5 Causal adequacy — P1 Define the fail-closed outcome when the hash record's origin in the approved tag workflow cannot be established — the exception for anyone who can create a release lets an immutable record enter the trust boundary without that approval. `docs/design/proposals/draft/0009-installable-package.md:129`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:407`; T5 Judgment — P1 Set one sdist graduation requirement — the draft requires both published files to have been installed by the suites while explicitly deferring whether the sdist is installed. This changes the evidence required before the first release can graduate. `docs/design/proposals/draft/0009-installable-package.md:362`, `docs/design/proposals/draft/0009-installable-package.md:523`; **P1 (two decided rules contradict for one state).** Take a declared hardened install whose source is not the published wheel, for example a wheel built locally and installed root-owned. Two rules in the draft give it different verdicts:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

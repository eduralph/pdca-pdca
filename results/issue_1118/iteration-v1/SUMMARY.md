# Result — issue 1118 / installable-package-proposal

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: a draft enhancement proposal,
  `docs/design/proposals/draft/0008-installable-package.md`. It proposes distributing
  pdca-harness as a PyPI-installable package by default, with Copier rendering kept as an
  explicit "eject", and it settles each of the seven points #1118 lists, so the maintainer
  can accept, rescope or withdraw it.
- Success criterion: 
  1. `docs/design/proposals/draft/0008-installable-package.md` exists (or `NNNN-…` with the
     next free number if 0008 is taken on Do's base; see Numbering). It is built from
     `docs/design/templates/proposal.md`, with frontmatter `type: proposal`,
     `status: draft`, `author: Eduard Ralph`,
     `tracking-issue: https://github.com/eduralph/pdca-harness/issues/1118` and
     `created: <DD.MM.YYYY HH:MM>`.
  2. It has the template's sections (Motivation, Design, Alternatives considered,
     Graduation criteria, Security impact, Backward compatibility, Open questions).
  3. Its Design section has one clearly headed subsection for each of #1118's items 1–7
     (extension points; instance-owned files + `pdca init`/`pdca sync` + doctor drift
     check; `pdca.toml` schema migration; confinement of the installed package; support
     shape + test matrix; migration of rendered instances; PyPI distribution). Each one
     states a decision, or names it explicitly as an open question with the options.
  4. A row `| [0008](draft/0008-installable-package.md) | … | draft | [#1118](…) |`, with
     the same number as criterion 1, is added to the index in
     `docs/design/proposals/README.md`.
  5. The target's docs checkers pass on the result (`docs/publishing/tools/lint_docs.py`;
     `render_site.py --check`, with no dangling internal link).
  6. Security impact describes the new trusted and untrusted inputs in prose, as
     `0005-disposable-job-vm.md` and `0006-least-privilege-agent-identity.md` do. The
     inputs are the PyPI package, the release workflow with OIDC trusted publishing, and
     package files that live outside the instance. It does not cite
     `.oss-scanner/threat_model.md`: the template names that file, but the target does not
     have it. No threat-model file is created or edited in this cycle.
- Repo + branch target: eduralph/pdca-harness @ main
- Scope (one logical fix) / out of scope: write the draft proposal 0008 and its index row, and nothing else /
  out of scope:
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - registering the PyPI name;
  - an ADR (ADR-0018: acceptance produces the ADR, not the draft);
  - editing ADR-0007 or any accepted proposal (immutable under `docs-immutability`);
  - the architecture chapters and roadmap.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix: unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0008-installable-package.md)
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

Review of draft proposal 0008 for #1118, which would make PyPI installation the default for pdca-harness and retain Copier as an explicit eject path.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by both affected paths before treating 0008 as new. The brief records merged and closed-PR searches for the index, but gives no result for the draft path, and the supplied checkout has only the base snapshot. `docs/design/proposals/README.md:28` |
| C2 Reproduction (red pre-fix) | N/A | This is a new proposal. Stashing the patch confirmed the draft and its index entry were absent on the base, and the base docs checks passed. `docs/design/proposals/README.md:28` |
| C3 Change | PASS | The patch delivers the draft and its matching index entry. ADR supersession and all packaging work remain decisions for subsequent changes. `docs/design/proposals/draft/0008-installable-package.md:38`, `docs/design/proposals/README.md:28` |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the proposal's substantive claims at sign-off under the brief's docs-only exception. The draft/index presence check changed from exit 1 to 0, and the C4 verifier exited 77 because the patch ships no test. `docs/design/proposals/README.md:28`, `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | PASS | Installing the driver independently would remove the per-instance Copier update from the default upgrade path, addressing the release lag described by the current distribution ADR. `docs/design/adr/0007-copier-template-distribution.md:19`, `docs/design/proposals/draft/0008-installable-package.md:350` |
| T1 Structure | PASS | The draft frontmatter, seven required template sections, seven design subsections, and ownership coverage for all 26 template roots and 23 files beneath the three expanded directories match the brief. `docs/design/templates/proposal.md:19`, `docs/design/proposals/draft/0008-installable-package.md:102` |
| T2 Shape | PASS | Lint, the 77-page site render, the tracked Markdown link check, and the ADR index passed independently. The link checker failed on the proposal index entry when the new file was omitted from a temporary Git index and passed when it was restored. `docs/design/proposals/README.md:28`, `.github/workflows/docs-check.yml:40` |
| T3 Runtime | PASS | The frozen run completed 61 root tests, including Copier update compatibility, and 4,079 offline driver tests with five skips. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3878` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the schema recovery and rendered-instance migration procedures consistent before implementation is sliced. The stated range check can reject the command needed to recover, and the rendered migration places a write ahead of its local-change check. `docs/design/proposals/draft/0008-installable-package.md:188`, `docs/design/proposals/draft/0008-installable-package.md:260` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to adopt package-first distribution and support Copier ejects, including whether the single-user confinement warning is acceptable when leaves can run unconfined. The choice sets the trust boundary and support obligations for every packaged instance. `docs/design/proposals/draft/0008-installable-package.md:211`, `docs/design/proposals/draft/0008-installable-package.md:232`, `template/pdca.toml.jinja:581` |

### Review evidence

- The disposable checkout matched the supplied patch and was restored after the stash check. The target's docs workflow commands passed locally with the actual renderer dependencies. The two checker test suites each ran six tests, the relative-link scan found zero broken links across 724 links, and the ADR checker reported zero problems across 16 ADRs. The frozen T2 logs corroborate lint and render only. The production-path log reports that there is no new test to inspect. `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`, `gate-logs/C5-prod-path.log:10`
- The local path-scoped Git query returned the synthetic base commit for the existing index and the base inventory showed proposals 0001–0007. The brief records a merged-history query for the index, a closed-unmerged search covering the index and packaging files, and a tracker keyword search. Full merged history and closed/rejected work for both affected paths cannot be independently corroborated from the supplied snapshot. `docs/design/proposals/README.md:21`
- The schema section says every driver command refuses unsupported schemas, then assigns recovery to `pdca migrate`. State which old schemas the migration command can read even when normal commands refuse them. The backward-compatibility instructions also need `pdca migrate --write` where they intend to apply the change. `docs/design/proposals/draft/0008-installable-package.md:188`, `docs/design/proposals/draft/0008-installable-package.md:428`
- In the rendered migration, step 1 writes `pdca.toml`, step 2 can stop on local changes, and step 3 removes files before writing the manifest. Specify where the original rendered bytes come from, stage validation before writes, and state how an interrupted migration preserves or restores the instance. The existing upgrade guide establishes that the answers file identifies the source and release and that Copier reproduces the old render. `docs/design/proposals/draft/0008-installable-package.md:258`, `docs/10-upgrading-an-instance.md:47`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review — issue 1118 / installable-package-proposal

Lens: correctness defects the patch introduces, plus reuse and simplification. This patch
only adds docs: a new draft proposal
(`docs/design/proposals/draft/0008-installable-package.md`) and one index row
(`docs/design/proposals/README.md:28`). So "correctness" here means whether the citations
are accurate and whether the design text agrees with itself. The gating `host-ci-docs` row
and the advisory T2 docs row both pass (gate-logs). C4 is 77 / unverifiable by design, as
the brief says.

I checked these against the target source, and they hold. ADR-0007:19-22 and :26-28;
ADR-0019:21-33; ADR-0008:19-22 and :29-30; ADR-0016:27; ADR-0018:36-38;
ADR-0002:21; `template/pyproject.toml.jinja:6,7,9,10,14,17`; `families.py:16,162`;
`leaves.py:150-155`; `config.py:903`; `pdca.toml.jinja:581-582,1192` (1,280 lines);
`bootstrap-tools.sh:12,257-261`; `install-leaf-sandbox.sh:9-14`; `install.ps1:1-4`;
`__init__.py:9`; `copier.yml:13,33,34,94-97`; `07-deployment-view.md:29-30,37-39,41-52`;
`02-constraints.md:32-35`; `10-upgrading-an-instance.md:95-101`; the `#810-security`
anchor. The counts also hold: 45,944 driver lines, 11,797 in `leaves.py`, 11 agent
wrappers, and `{{ cli_name }}` in 15 files. The section 2 table covers every top-level
entry of `git ls-tree HEAD template/` (31 entries). Nothing is missing.

## Findings

- NEEDS-HUMAN [impl] — **The wheel-contents list and the build check leave out classes
  that the proposal itself defines.**
  - `docs/design/proposals/draft/0008-installable-package.md:329-333` says the wheel
    carries "every **sync** and **package** entry".
  - But the **instance** class is "written once by `pdca init` from a skeleton" (`:97`).
    Examples are `engine/scripts/run-verify.sh`, `pdca.toml`, `docs/INTEGRATION.md`,
    `CONTRIBUTING.md`, `NOTICE` and `process/act-log.md`. Those skeletons have to ship in
    the wheel too.
  - So does the package-owned part of every **merge** file (`:99`): the `AGENTS.md` /
    `CLAUDE.md` block, the `.gitignore` lines, the `.claude/settings.json` defaults and
    the `pdca.toml` schema.
  - The section 5 **build** check (`:246-247`) only asserts the package-class files, so a
    wheel without the init skeletons would pass it, and `pdca init` would then fail.
  - Fix: widen both places to "sync, package, plus instance skeletons and merge-file
    package parts".
- NEEDS-HUMAN [impl] — **`harness-sync` is described one way in section 2 and another way
  in Security impact.**
  - Section 2 (`:177-180`) defines the row's outcomes as **stale**, **edited** and
    **missing** only.
  - Security impact (`:409`) relies on that row to report "every overlay in use".
  - Overlay reporting is a security mitigation, so it needs to be in the row's definition.
    Otherwise the mitigation has nothing behind it.
  - Fix: add an **overlay** outcome (informational) to `:177-180`.
- **Reuse, and a weak citation for "Today `doctor` has no such check"** (`:173-174`). The
  claim is cited to ADR-0008:21-22, which doesn't show it. `doctor` already has a
  byte-for-byte drift check of the same kind for the secret guard: it re-runs the reviewed
  `activate.sh` in a throwaway copy and compares every artifact, so "drift, a stale
  version or a modified hook … all show up as a difference"
  (`template/src/pdca_harness/doctor.py:741-750`). The proposal should cite that check as
  precedent, and the `harness-sync` design could reuse it. It should also narrow the claim
  to "no check of harness-owned files" and cite `doctor.py`.
- **Citation nit:** `:326` cites `.github/workflows/docs-check.yml:20-21` for "pins every
  action by commit SHA and sets `persist-credentials: false`". Lines 20-21 are
  `permissions: contents: read`. The SHA pin is at :27 and `persist-credentials: false` at
  :29. Either cite `:27-29` only, or add least-privilege permissions to the claim.
- **Two factual claims have no citation** (the brief asks for path:line on every claim
  about today's harness):
  - `:290` "The driver finds its instance from the working directory" is true. Cite
    `template/src/pdca_harness/config.py:632,1038-1045` (`_find_root` walks up from
    `Path.cwd()` to `pdca.toml`).
  - `:185` "keys are renamed and moved between releases" has no evidence. Cite a rename
    (commit or changelog), or soften the claim.

Nothing else on the rubric applies. There is no code, workflow, `template/` or config-key
change, so the template-sync convention is not triggered. The migration in section 6
already says "every check runs before the first write" (`:269-270`), which matches the
rubric's partial-state class. Section 4's confinement row fails closed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm prior art by both affected paths before treating 0008 as new. The brief records merged and closed-PR searches for the index, but gives no result for the draft path, and the supplied checkout has only the base snapshot. `docs/design/proposals/README.md:28`
- [ ] C4 Verification (red→green) — Judge the proposal's substantive claims at sign-off under the brief's docs-only exception. The draft/index presence check changed from exit 1 to 0, and the C4 verifier exited 77 because the patch ships no test. `docs/design/proposals/README.md:28`, `gate-logs/C4-verify.log:10`
- [ ] T5 Judgment — Make the schema recovery and rendered-instance migration procedures consistent before implementation is sliced. The stated range check can reject the command needed to recover, and the rendered migration places a write ahead of its local-change check. `docs/design/proposals/draft/0008-installable-package.md:188`, `docs/design/proposals/draft/0008-installable-package.md:260`
- [ ] Validation — fitness-to-purpose — Decide whether to adopt package-first distribution and support Copier ejects, including whether the single-user confinement warning is acceptable when leaves can run unconfined. The choice sets the trust boundary and support obligations for every packaged instance. `docs/design/proposals/draft/0008-installable-package.md:211`, `docs/design/proposals/draft/0008-installable-package.md:232`, `template/pdca.toml.jinja:581`
- [ ] **The wheel-contents list and the build check leave out classes that the proposal itself defines.**
- [ ] **`harness-sync` is described one way in section 2 and another way in Security impact.**
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0008-installable-package.md)
- [ ] **The brief has no default rule for a fact that has drifted since Plan.** The brief pins its facts to `origin/main` (`3192c44`), and Do must "cite path:line on the target branch for every factual claim". Several of those facts can change before Do runs:
- [ ] **The number 0008 may be taken by the time this lands.** The brief's evidence is "Numbers 0001–0007 are taken, so 0008 is the next free one" and "Open PRs: none". ADR-0018 says numbers are "never reused" (`docs/design/adr/0018-proposal-and-spec-process.md:31-32`), and the index ends at 0007 (`docs/design/proposals/README.md`, 0007 row). Criteria 1 and 4 hard-code `0008`. The ordering note lets this bundle "share any wave", so another bundle or PR could also claim 0008 before merge. The brief does not say whether Do renumbers to the next free number, which would change criteria 1 and 4, or holds. This is unlikely, but the brief should say which rule applies.
- [ ] **The template's Security impact section points at a threat model that is not in the repo, and the brief's scope does not settle it.** Criterion 2 requires the Security impact section. The template tells the author: "Which untrusted inputs from `.oss-scanner/threat_model.md` does this touch? … Update the threat model in the same change if so" (`docs/design/templates/proposal.md`, Security impact section). No such file is in the repo: `git ls-files | grep -i threat` returns nothing. This proposal clearly adds new trusted or untrusted inputs: a PyPI-published package, a release workflow with OIDC trusted publishing, and package files that live outside the instance (item 4). Scope says "the draft proposal 0008 and its index row, and nothing else", but the out-of-scope list does not name the threat model. So Do has to pick one of three courses: create or update a threat model (scope creep), cite a missing path (it is a dotfile path, so it may slip past `render_site.py --check`), or just describe the inputs as the peers do (`0006-least-privilege-agent-identity.md:1245-1251` and `0005-disposable-job-vm.md:308-314` describe them in prose and do not cite the file). The brief should state the third course explicitly: "Security impact describes the new inputs in prose, as 0005 and 0006 do; no threat-model file is created or edited in this cycle."
- [ ] **The brief says the item-2 list is complete, but it is not, so criterion 3 cannot be checked as written.** The Design section says the proposal "must classify every one" of the files the render writes, and it lists them from "`git ls-tree origin/main template/`". `template/` holds more than that list:
- [ ] **The brief does not mention that the instance files are Jinja templates, and that collides with the ADR-0008 constraint it does cite.** The agents ship as `template/.claude/agents/*.md.jinja`. They use `{{ project_name }}` (9 times), `{{ cli_name }}`, `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`. `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too. A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja for `pdca init`/`pdca sync`. So item 2 hides a design decision the brief never asks for: how the files are parameterized without Copier or Jinja. Options include `string.Template`, a re-templating pass, or a runtime config lookup instead of render-time values. The brief should add this to item 2 so the proposal makes the call or lists it as an open question.
- [ ] **Item 7 misses two facts in the same file it cites.**
- [ ] **The machine check in criterion 5 is named after a script the target does not have.** The Falsifiability and Test-file lines point to "T2 `engine/scripts/run-docs-check.sh`". The target has neither `engine/scripts/` nor any `run-docs-check` file; the only gate script is `template/engine/scripts/run-verify.sh`. The script is presumably a gate in the pdca-pdca instance, and "INTEGRATION §4" also lives in the instance, so neither can be checked from `$PDCA_TARGET`. The brief should say where the script lives, or name the target-native equivalent: `.github/workflows/docs-check.yml:41,44` (`lint_docs.py`, `render_site.py --check --out ./build`), plus the base-version checker runs at `:63-83`. Otherwise the one falsifiable criterion rests on something Check may not find.
- [ ] **A small correction of the issue is not addressed.** The issue's Why bullet says "pdca-pdca is rendered from v0.59.0". The brief corrects that to v0.60.0, citing pdca-pdca `a216e6f`, which is not visible from the target. The brief also tells Do to cite path:line on the target for every factual claim. Either let Do cite the instance commit explicitly, or drop the version number from the Motivation. As written, the two instructions conflict.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the proposal's substantive claims at sign-off under the brief's docs-only exception. The draft/index presence check changed from exit 1 to 0, and the C4 verifier exited 77 because the patch ships no test. `docs/design/proposals/README.md:28`, `gate-logs/C4-verify.log:10`; T5 Judgment — Make the schema recovery and rendered-instance migration procedures consistent before implementation is sliced. The stated range check can reject the command needed to recover, and the rendered migration places a write ahead of its local-change check. `docs/design/proposals/draft/0008-installable-package.md:188`, `docs/design/proposals/draft/0008-installable-package.md:260`; **The wheel-contents list and the build check leave out classes that the proposal itself defines.**; **`harness-sync` is described one way in section 2 and another way in Security impact.**. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

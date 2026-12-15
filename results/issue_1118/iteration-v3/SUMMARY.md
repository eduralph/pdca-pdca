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

Review of issue #1118’s draft proposal to distribute pdca-harness through PyPI by default and retain Copier as an explicit eject path.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a seven-point draft for a maintainer decision and gives separate acceptance criteria for the document and its mechanical checks. Merged history and closed-unmerged work were checked by both changed paths. `brief.md:17`, `brief.md:89` |
| C2 Reproduction (red pre-fix) | N/A | This is a new design document with no runtime defect to reproduce. The draft-and-index presence assertion exited 1 after stashing the patch. `brief.md:42`, `docs/design/proposals/README.md:28` |
| C3 Change | PASS | The patch delivers the draft and its index entry within the agreed scope. It addresses all seven issue points and reserves the superseding ADR for acceptance. `docs/design/proposals/README.md:28`, `docs/design/proposals/draft/0008-installable-package.md:44` |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the draft’s substantive correctness under the docs-only exception — the independent presence assertion went 1→0, and the bundle verifier exited 77 because the patch ships no executable test. `brief.md:42`, `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | PASS | Distributing the driver and its shared artifacts as a wheel directly addresses the delay caused by per-instance Copier updates. The production-path scanner found zero new test files to assess. `docs/design/proposals/draft/0008-installable-package.md:21`, `docs/design/proposals/draft/0008-installable-package.md:41`, `gate-logs/C5-prod-path.log:10` |
| T1 Structure | PASS | Frontmatter, required headings, all seven Design subsections, and the draft index entry match the proposal rules. The classification covers all 26 top-level template entries and all 23 tracked files under the three directories named in the brief. `docs/design/templates/proposal.md:1`, `docs/design/proposals/draft/0008-installable-package.md:123` |
| T2 Shape | PASS | The patched docs passed lint, the 77-page site render and link audit, both base-source scanners, and the workflow’s checker tests. Both frozen docs gates also show successful lint and render runs. `.github/workflows/docs-check.yml:40`, `gate-logs/T2-docs.log:11`, `gate-logs/host-ci-docs.log:11` |
| T3 Runtime | PASS | The frozen root and driver suites passed. The local reruns hit the same installed `bwrap` trust failure on the stashed base and restored patch, so the failure is a host caveat. `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/tests/test_leaf_sandbox_install.py:1299` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The deferred gate’s substantive audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the proposed release, CI, migration and confinement checks executable as specified — an initial RC can reach plain installs, the shared re-gate lacks a packaged install path, migration leaves write collisions unchecked, and a missing manifest can suppress confinement checks. `docs/design/proposals/draft/0008-installable-package.md:541`, `docs/design/proposals/draft/0008-installable-package.md:201`, `docs/design/proposals/draft/0008-installable-package.md:460`, `docs/design/proposals/draft/0008-installable-package.md:386` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to approve package-by-default with an explicit eject and the installation requirements for hosts with unconfined leaves — this sets the support and trust model for the implementation slices. `docs/design/proposals/draft/0008-installable-package.md:392`, `docs/design/proposals/draft/0008-installable-package.md:347` |

### T5 findings

- **Define the first candidate’s distribution channel or final-only install rule.** Section 7 publishes versioned candidates to PyPI and promises a plain install skips them. In a dry run with pip 26.1.2 and only a valid `1.0rc1` wheel available, pip returned 0 and printed `Would install …-1.0rc1`. Repeating with `--only-final` returned 1. The graduation check should cover a first release with no compatible final available. `docs/design/proposals/draft/0008-installable-package.md:541`, `docs/design/proposals/draft/0008-installable-package.md:612`. [pip’s pre-release selection rules](https://pip.pypa.io/en/stable/user_guide/#controlling-pre-release-installation)
- **Specify how Check gates installs the driver in each layout.** The current workflow runs `pip install -e .`, while the draft drops `pyproject.toml` in packaged instances and requires the shared workflow to match byte for byte. I rendered the workflow with Copier and confirmed that its install step exited 1 in a tree without project metadata. The test matrix should exercise the required re-gate using the packaged release as well as local source in an ejected instance. `template/.github/workflows/check-gates.yml.jinja:29`, `docs/design/proposals/draft/0008-installable-package.md:130`, `docs/design/proposals/draft/0008-installable-package.md:151`, `docs/design/proposals/draft/0008-installable-package.md:201`
- **Check every planned write destination for collisions before migration.** Phase 1 compares files emitted by the reference Copier render. Phase 2 also writes a new manifest, so the comparison leaves a committed instance file already at `.pdca/manifest.json` unprotected. Conditional sync outputs have the same gap if the retained TOML enables an output Copier omitted. I rendered with `ship_ci_workflow=false` and confirmed that an instance-owned workflow at the omitted path can exist in a clean, committed checkout. Require a preflight conflict for occupied paths outside the reference render and test that it leaves the worktree byte for byte unchanged. `copier.yml:30`, `docs/design/proposals/draft/0008-installable-package.md:185`, `docs/design/proposals/draft/0008-installable-package.md:460`, `docs/design/proposals/draft/0008-installable-package.md:481`
- **Make missing confinement evidence fail closed and make the clean-install recipe reachable.** The draft identifies packaged mode by the manifest, so loss of that file can make both checks inapplicable. Require an independent way to recognize packaged mode and a test for a missing manifest. Also specify the installation prerequisite in the graduation recipe: the present publisher and interactive leaves are unconfined, so a writable user install fails the draft’s own rule on that topology. `docs/design/proposals/draft/0008-installable-package.md:347`, `docs/design/proposals/draft/0008-installable-package.md:386`, `docs/design/proposals/draft/0008-installable-package.md:614`, `docs/design/architecture/08-crosscutting-concepts.md:172`, `docs/design/architecture/08-crosscutting-concepts.md:179`

### Evidence notes

- I stashed the patch including the untracked draft, ran the presence assertion and docs checks, popped the stash, and repeated the checks. The site rendered 76 pages on the base and 77 after the patch. Both link audits passed. The patched-tree workflow scanners reported 724 relative links with zero broken and 16 ADRs with zero problems. The reverse apply check confirmed that the reviewed patch was restored.
- I queried merged GitHub history at the frozen base for each changed path and compared the existing proposal inventory. The proposal index has earlier design work and the new draft path has no merged history. I enumerated all file lists for 14 closed-unmerged PRs and found neither changed path. Tracker searches for PyPI, eject and installable package identified #1118 and the unrelated dependency-gating issue #722. The three PyPI JSON name lookups returned 404 during review.
- The frozen production-path log reports no new test file. The target’s reference scanner prints a generic import-pass line for zero added tests, so I also checked its parsed set of added test files directly and confirmed it was empty. `template/scripts/checks/test_exercises_production.py:57`, `gate-logs/C5-prod-path.log:10`

- The frozen T3 log records 61 root tests passing, including update compatibility, and 4,079 offline driver cases with five skips. The disposable target has no release tags, so the local root rerun skipped update compatibility. Its render-and-run test and the independent offline driver rerun both surfaced the real installed-copy test. An isolated run of that test failed identically on the stashed base and restored patch. The sandbox exposes the installed `bwrap` and its containing directory as owned by `nobody`; the unchanged trust predicate requires UID 0. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3891`, `template/src/pdca_harness/leaves.py:668`, `template/tests/test_leaf_sandbox_install.py:1299`

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1118, draft proposal 0008 (installable package)

The patch is docs only: a new draft proposal and one index row. So "correctness" here means
the proposal's own design: its internal consistency, and whether its claims about today's
harness match the target. I checked the classification table against
`git ls-tree HEAD template/` and the entries under `.claude/`, `scripts/` and `docs/`; all 26
top-level entries and every sub-entry are classified. I also spot-checked the cited
path:line claims, which hold on the base: `families.py:15-16,161-162`,
`leaves.py:136-200,668-718,6165-6173,8081-8088`, `config.py:632,744-751,903,1038-1045`,
`copier.yml:33-34,49-54,90-97,109-116`, `doctor.py:741-753`, `template/pdca.toml.jinja:572-588`,
the counts of 15 `{{ cli_name }}` files, 31 `{% %}` tags, 1,280 lines and 11 wrappers, and
`template/Makefile:77`. The gates (`host-ci-docs` and T2 docs lint and link audit) pass. C4 is
77 by the brief's design. The index row mirrors the 0006 row.

The new file's line numbers below are those of
`docs/design/proposals/draft/0008-installable-package.md` as applied at `$PDCA_TARGET`.

- NEEDS-HUMAN [impl] — The `cli_name` shim breaks the proposal's own equivalence test.
  §7 says that for a namespaced `cli_name`, "`pdca init` can write a one-line shim,
  `<cli_name>`" (`docs/design/proposals/draft/0008-installable-package.md:519-520`). But that
  shim is not a row in §2's classification table. The equivalence test runs every answer
  condition both ways and fails on "Anything else, in either tree … a file that the table
  does not classify" (`:196-210`). `cli_name` is a Copier answer (`copier.yml:93-97`), so a
  matrix with a namespaced `cli_name` fails its own test. The same applies to the Makefile
  wrapper that `pdca init --with-makefile` writes "as an instance file" (`:139`, `:688`)
  while the table classifies `Makefile` as **dropped**. Neither file is in §7's wheel
  contents (`:559-576`) or in the table-driven build check (`:410-415`). Give the shim and
  the optional Makefile wrapper their own rows (class **instance**, conditional on the
  answer or flag), so that the table, the build check and the equivalence test still agree.
- NEEDS-HUMAN [impl] — `package-confinement` misses a bundle root that sits outside the
  instance. The Location rule says every non-builder role "writes into its bundle", but it
  refuses only "the whole instance root, every lane worktree and git directory, the shared
  object store, the Do output root and the temporary directory" (`:337-346`). It argues that
  the bundle root is "inside the instance root by default". Yet `bundle_root` can be any
  path: `root / paths.get("bundle_root", …)` returns an absolute value unchanged, and
  `PDCA_BUNDLE_ROOT` overrides it (`template/src/pdca_harness/config.py:775-778`). If an
  instance puts its bundles outside the root, those roles can write next to a package
  installed there, and this row passes. Add the resolved bundle root, after the env
  override, to the refused set. The row should then fail closed like the rest of it.
- NEEDS-HUMAN [impl] — The migration's answers-file comparison can stop a clean instance.
  §6 step 3 requires every rendered file under a **dropped** entry to be unchanged
  (`:461-464`), and Phase 2 removes "the answers file among them" (`:482-484`). But one
  hand-edit to `.copier-answers.yml` is documented: rewriting a relative `_src_path` to an
  absolute path or the template URL (`docs/01-render-and-integrate.md:23-30`,
  `docs/10-upgrading-an-instance.md:39`). A reference render's answers file records the
  source argument that the migration passed, so it can differ from the instance's file
  without any local change. The answers file is the input to step 2 and is dropped anyway,
  so step 3 should exempt it, or at least `_src_path`, from the unchanged rule.
- NEEDS-HUMAN [impl] — The fix named for a `pdca.toml` with no `schema` line can't work for
  the case it names first. §3 says such a file "predates the first packaged release" and
  names "the line that a render of the instance's own release writes" (`:295-299`). A
  release from before the first packaged one writes no `schema` line, so for that case the
  named fix produces nothing. The working path is in §6 step 1 (`:446-452`): `copier update`
  to a packaged release, then `pdca init --from-rendered`. Name it here, so that a pre-packaged
  instance whose operator runs the installed `pdca` gets a fix it can carry out.
- Reuse/simplification: nothing to raise. The proposal reuses existing mechanisms instead
  of inventing parallel ones: the guard-check shape in `doctor`
  (`template/src/pdca_harness/doctor.py:741-750`), the fail-closed root-owned check
  (`template/src/pdca_harness/leaves.py:668-718`) and the `config.py` root walk. Its single
  classification table feeds `init`, `sync`, `doctor` and the build check, which is the
  right way to avoid duplicated logic.
- Correctness of the rest: nothing else found on this lens. The round-2 carry-forward items
  are addressed in the text: merge parts are already in place before migration (`:485-493`),
  removal is file by file (`:483-486`), the digest covers wheel-only rows (`:362-373`), and
  `schema = CURRENT` survives migration (`:488-491`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the draft’s substantive correctness under the docs-only exception — the independent presence assertion went 1→0, and the bundle verifier exited 77 because the patch ships no executable test. `brief.md:42`, `gate-logs/C4-verify.log:10`
- [ ] T5 Judgment — Make the proposed release, CI, migration and confinement checks executable as specified — an initial RC can reach plain installs, the shared re-gate lacks a packaged install path, migration leaves write collisions unchecked, and a missing manifest can suppress confinement checks. `docs/design/proposals/draft/0008-installable-package.md:541`, `docs/design/proposals/draft/0008-installable-package.md:201`, `docs/design/proposals/draft/0008-installable-package.md:460`, `docs/design/proposals/draft/0008-installable-package.md:386`
- [ ] Validation — fitness-to-purpose — Decide whether to approve package-by-default with an explicit eject and the installation requirements for hosts with unconfined leaves — this sets the support and trust model for the implementation slices. `docs/design/proposals/draft/0008-installable-package.md:392`, `docs/design/proposals/draft/0008-installable-package.md:347`
- [ ] The `cli_name` shim breaks the proposal's own equivalence test. §7 says that for a namespaced `cli_name`, "`pdca init` can write a one-line shim, `<cli_name>`" (`docs/design/proposals/draft/0008-installable-package.md:519-520`). But that shim is not a row in §2's classification table. The equivalence test runs every answer condition both ways and fails on "Anything else, in either tree … a file that the table does not classify" (`:196-210`). `cli_name` is a Copier answer (`copier.yml:93-97`), so a matrix with a namespaced `cli_name` fails its own test. The same applies to the Makefile wrapper that `pdca init --with-makefile` writes "as an instance file" (`:139`, `:688`) while the table classifies `Makefile` as **dropped**. Neither file is in §7's wheel contents (`:559-576`) or in the table-driven build check (`:410-415`). Give the shim and the optional Makefile wrapper their own rows (class **instance**, conditional on the answer or flag), so that the table, the build check and the equivalence test still agree.
- [ ] `package-confinement` misses a bundle root that sits outside the instance. The Location rule says every non-builder role "writes into its bundle", but it refuses only "the whole instance root, every lane worktree and git directory, the shared object store, the Do output root and the temporary directory" (`:337-346`). It argues that the bundle root is "inside the instance root by default". Yet `bundle_root` can be any path: `root / paths.get("bundle_root", …)` returns an absolute value unchanged, and `PDCA_BUNDLE_ROOT` overrides it (`template/src/pdca_harness/config.py:775-778`). If an instance puts its bundles outside the root, those roles can write next to a package installed there, and this row passes. Add the resolved bundle root, after the env override, to the refused set. The row should then fail closed like the rest of it.
- [ ] The migration's answers-file comparison can stop a clean instance. §6 step 3 requires every rendered file under a **dropped** entry to be unchanged (`:461-464`), and Phase 2 removes "the answers file among them" (`:482-484`). But one hand-edit to `.copier-answers.yml` is documented: rewriting a relative `_src_path` to an absolute path or the template URL (`docs/01-render-and-integrate.md:23-30`, `docs/10-upgrading-an-instance.md:39`). A reference render's answers file records the source argument that the migration passed, so it can differ from the instance's file without any local change. The answers file is the input to step 2 and is dropped anyway, so step 3 should exempt it, or at least `_src_path`, from the unchanged rule.
- [ ] The fix named for a `pdca.toml` with no `schema` line can't work for the case it names first. §3 says such a file "predates the first packaged release" and names "the line that a render of the instance's own release writes" (`:295-299`). A release from before the first packaged one writes no `schema` line, so for that case the named fix produces nothing. The working path is in §6 step 1 (`:446-452`): `copier update` to a packaged release, then `pdca init --from-rendered`. Name it here, so that a pre-packaged instance whose operator runs the installed `pdca` gets a fix it can carry out.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0008-installable-package.md)
- [ ] **The brief has no default rule for a fact that has drifted since Plan.** The brief pins its facts to `origin/main` (`3192c44`), and Do must "cite path:line on the target branch for every factual claim". Several of those facts can change before Do runs:
- [ ] **The number 0008 may be taken by the time this lands.** The brief's evidence is "Numbers 0001–0007 are taken, so 0008 is the next free one" and "Open PRs: none". ADR-0018 says numbers are "never reused" (`docs/design/adr/0018-proposal-and-spec-process.md:31-32`), and the index ends at 0007 (`docs/design/proposals/README.md`, 0007 row). Criteria 1 and 4 hard-code `0008`. The ordering note lets this bundle "share any wave", so another bundle or PR could also claim 0008 before merge. The brief does not say whether Do renumbers to the next free number, which would change criteria 1 and 4, or holds. This is unlikely, but the brief should say which rule applies.
- [ ] **The template's Security impact section points at a threat model that is not in the repo, and the brief's scope does not settle it.** Criterion 2 requires the Security impact section. The template tells the author: "Which untrusted inputs from `.oss-scanner/threat_model.md` does this touch? … Update the threat model in the same change if so" (`docs/design/templates/proposal.md`, Security impact section). No such file is in the repo: `git ls-files | grep -i threat` returns nothing. This proposal clearly adds new trusted or untrusted inputs: a PyPI-published package, a release workflow with OIDC trusted publishing, and package files that live outside the instance (item 4). Scope says "the draft proposal 0008 and its index row, and nothing else", but the out-of-scope list does not name the threat model. So Do has to pick one of three courses: create or update a threat model (scope creep), cite a missing path (it is a dotfile path, so it may slip past `render_site.py --check`), or just describe the inputs as the peers do (`0006-least-privilege-agent-identity.md:1245-1251` and `0005-disposable-job-vm.md:308-314` describe them in prose and do not cite the file). The brief should state the third course explicitly: "Security impact describes the new inputs in prose, as 0005 and 0006 do; no threat-model file is created or edited in this cycle."
- [ ] **The brief says the item-2 list is complete, but it is not, so criterion 3 cannot be checked as written.** The Design section says the proposal "must classify every one" of the files the render writes, and it lists them from "`git ls-tree origin/main template/`". `template/` holds more than that list:
- [ ] **The brief does not mention that the instance files are Jinja templates, and that collides with the ADR-0008 constraint it does cite.** The agents ship as `template/.claude/agents/*.md.jinja`. They use `{{ project_name }}` (9 times), `{{ cli_name }}`, `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`. `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too. A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja for `pdca init`/`pdca sync`. So item 2 hides a design decision the brief never asks for: how the files are parameterized without Copier or Jinja. Options include `string.Template`, a re-templating pass, or a runtime config lookup instead of render-time values. The brief should add this to item 2 so the proposal makes the call or lists it as an open question.
- [ ] **Item 7 misses two facts in the same file it cites.**
- [ ] **The machine check in criterion 5 is named after a script the target does not have.** The Falsifiability and Test-file lines point to "T2 `engine/scripts/run-docs-check.sh`". The target has neither `engine/scripts/` nor any `run-docs-check` file; the only gate script is `template/engine/scripts/run-verify.sh`. The script is presumably a gate in the pdca-pdca instance, and "INTEGRATION §4" also lives in the instance, so neither can be checked from `$PDCA_TARGET`. The brief should say where the script lives, or name the target-native equivalent: `.github/workflows/docs-check.yml:41,44` (`lint_docs.py`, `render_site.py --check --out ./build`), plus the base-version checker runs at `:63-83`. Otherwise the one falsifiable criterion rests on something Check may not find.
- [ ] **A small correction of the issue is not addressed.** The issue's Why bullet says "pdca-pdca is rendered from v0.59.0". The brief corrects that to v0.60.0, citing pdca-pdca `a216e6f`, which is not visible from the target. The brief also tells Do to cite path:line on the target for every factual claim. Either let Do cite the instance commit explicitly, or drop the version number from the Motivation. As written, the two instructions conflict.
- [ ] C1 Spec — Confirm prior art by both affected paths before treating 0008 as new. The brief records merged and closed-PR searches for the index, but gives no result for the draft path, and the supplied checkout has only the base snapshot. `docs/design/proposals/README.md:28`
- [ ] C3 Change — Decide which draft keeps 0008 — both changes use that number and edit the same index, while 0008 is still free on `main`. `docs/design/proposals/README.md:28`, `docs/design/adr/0018-proposal-and-spec-process.md:32`. [Competing draft PR #1199](https://github.com/eduralph/pdca-harness/pull/1199/files)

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the draft’s substantive correctness under the docs-only exception — the independent presence assertion went 1→0, and the bundle verifier exited 77 because the patch ships no executable test. `brief.md:42`, `gate-logs/C4-verify.log:10`; T5 Judgment — Make the proposed release, CI, migration and confinement checks executable as specified — an initial RC can reach plain installs, the shared re-gate lacks a packaged install path, migration leaves write collisions unchecked, and a missing manifest can suppress confinement checks. `docs/design/proposals/draft/0008-installable-package.md:541`, `docs/design/proposals/draft/0008-installable-package.md:201`, `docs/design/proposals/draft/0008-installable-package.md:460`, `docs/design/proposals/draft/0008-installable-package.md:386`; The `cli_name` shim breaks the proposal's own equivalence test. §7 says that for a namespaced `cli_name`, "`pdca init` can write a one-line shim, `<cli_name>`" (`docs/design/proposals/draft/0008-installable-package.md:519-520`). But that shim is not a row in §2's classification table. The equivalence test runs every answer condition both ways and fails on "Anything else, in either tree … a file that the table does not classify" (`:196-210`). `cli_name` is a Copier answer (`copier.yml:93-97`), so a matrix with a namespaced `cli_name` fails its own test. The same applies to the Makefile wrapper that `pdca init --with-makefile` writes "as an instance file" (`:139`, `:688`) while the table classifies `Makefile` as **dropped**. Neither file is in §7's wheel contents (`:559-576`) or in the table-driven build check (`:410-415`). Give the shim and the optional Makefile wrapper their own rows (class **instance**, conditional on the answer or flag), so that the table, the build check and the equivalence test still agree.; `package-confinement` misses a bundle root that sits outside the instance. The Location rule says every non-builder role "writes into its bundle", but it refuses only "the whole instance root, every lane worktree and git directory, the shared object store, the Do output root and the temporary directory" (`:337-346`). It argues that the bundle root is "inside the instance root by default". Yet `bundle_root` can be any path: `root / paths.get("bundle_root", …)` returns an absolute value unchanged, and `PDCA_BUNDLE_ROOT` overrides it (`template/src/pdca_harness/config.py:775-778`). If an instance puts its bundles outside the root, those roles can write next to a package installed there, and this row passes. Add the resolved bundle root, after the env override, to the refused set. The row should then fail closed like the rest of it.; The migration's answers-file comparison can stop a clean instance. §6 step 3 requires every rendered file under a **dropped** entry to be unchanged (`:461-464`), and Phase 2 removes "the answers file among them" (`:482-484`). But one hand-edit to `.copier-answers.yml` is documented: rewriting a relative `_src_path` to an absolute path or the template URL (`docs/01-render-and-integrate.md:23-30`, `docs/10-upgrading-an-instance.md:39`). A reference render's answers file records the source argument that the migration passed, so it can differ from the instance's file without any local change. The answers file is the input to step 2 and is dropped anyway, so step 3 should exempt it, or at least `_src_path`, from the unchanged rule.; The fix named for a `pdca.toml` with no `schema` line can't work for the case it names first. §3 says such a file "predates the first packaged release" and names "the line that a render of the instance's own release writes" (`:295-299`). A release from before the first packaged one writes no `schema` line, so for that case the named fix produces nothing. The working path is in §6 step 1 (`:446-452`): `copier update` to a packaged release, then `pdca init --from-rendered`. Name it here, so that a pre-packaged instance whose operator runs the installed `pdca` gets a fix it can carry out.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

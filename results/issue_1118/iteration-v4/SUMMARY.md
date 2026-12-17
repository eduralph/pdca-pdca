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

Review of #1118’s draft proposal and index entry for PyPI-first pdca-harness distribution with Copier as an explicit eject.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The agreed deliverable is a draft that addresses all seven distribution decisions and leaves acceptance to the maintainer. The brief gives concrete checks for the draft, its index entry, and the documentation build. `brief.md:12`, `docs/design/adr/0018-proposal-and-spec-process.md:30`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the assertion requiring both draft 0008 and its index entry exited 1, establishing the pre-change baseline for the requested artifact. `docs/design/proposals/README.md:28`. |
| C3 Change | PASS | The patch stays within the approved scope of one new draft and one index entry. `docs/design/proposals/draft/0008-installable-package.md:4`, `docs/design/proposals/README.md:28`. |
| C4 Verification (red→green) | N/A | The brief exempts executable red→green for this documentation-only cycle. The draft/index assertion went 1→0, and the frozen verifier exited 77 because the patch ships no test. The gate already sends that outcome to sign-off. `brief.md:42`, `gate-logs/C4-verify.log:7`, `template/src/pdca_harness/assemble.py:425`. |
| C5 Causal adequacy | N/A | This draft introduces no executable fix or capability probe. The re-run production-path scan found zero added test files, consistent with the frozen log. `template/scripts/checks/test_exercises_production.py:30`, `gate-logs/C5-prod-path.log:10`. |
| T1 Structure | PASS | Draft frontmatter, seven required template sections, seven issue subsections, the complete template inventory, and the matching draft index entry are present. `docs/design/proposals/draft/0008-installable-package.md:1`, `docs/design/proposals/draft/0008-installable-package.md:103`, `docs/design/proposals/README.md:28`. |
| T2 Shape | PASS | The patched site rendered 77 pages, including the indexed proposal. Docs lint, the link audit, and the workflow’s base-version relative-link and ADR checks passed using the real renderer dependencies. `.github/workflows/docs-check.yml:37`, `gate-logs/T2-docs.log:10`, `gate-logs/host-ci-docs.log:10`. |
| T3 Runtime | PASS | The frozen root and driver suites completed successfully, including the Copier update cases. Both local reruns hit the same host-installed `bwrap` ownership check, detailed below. `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:93`, `gate-logs/T3-suite.log:3879`, `template/tests/test_leaf_sandbox_install.py:1293`. |
| T4 Contribution | N/A | The PR description and commit message are drafted after Check. The contribution gate deferred its substantive audit to the required publish rerun. `gate-logs/T4-contribution.log:10`. |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the migration, drift checks, driver classification, and release matrix consistent before slicing implementation — the current draft can remove the requested Makefile, miss stale merge content, accept an unidentified driver as rendered, and require release artifacts before they exist. `docs/design/proposals/draft/0008-installable-package.md:591`, `docs/design/proposals/draft/0008-installable-package.md:279`, `docs/design/proposals/draft/0008-installable-package.md:448`, `docs/design/proposals/draft/0008-installable-package.md:498`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether package-first distribution is suitable with an administrator-owned install wherever leaves run unconfined — that changes the default operator setup and needs an explicit support stance for Windows and the continuing Copier path. `docs/design/proposals/draft/0008-installable-package.md:435`, `docs/design/proposals/draft/0008-installable-package.md:465`, `docs/design/proposals/draft/0008-installable-package.md:159`, `README.md:60`. |

### Draft findings

- **Preserve the Makefile wrapper during migration.** The collision check permits replacing the unchanged rendered Makefile. Phase 2 writes the requested wrapper to `Makefile` and then removes render-produced files in the dropped class, which also includes `Makefile`. Give the path one final action and exercise `pdca init --from-rendered --with-makefile` with an assertion that the wrapper survives. `docs/design/proposals/draft/0008-installable-package.md:143`, `docs/design/proposals/draft/0008-installable-package.md:580`, `docs/design/proposals/draft/0008-installable-package.md:591`.
- **Detect stale package-owned merge content.** The manifest stores merge-block hashes, but the **behind** outcome checks changed inputs only for sync files. A change to `project_name` can leave a `CLAUDE.md` block byte-for-byte equal to its recorded hash while the current template would generate different content. Compare the inputs or expected package block for merge files as well, and cover a change to an answer used by a merge block. `docs/design/proposals/draft/0008-installable-package.md:207`, `docs/design/proposals/draft/0008-installable-package.md:254`, `docs/design/proposals/draft/0008-installable-package.md:273`, `template/CLAUDE.md.jinja:1`.
- **Require positive identification of the rendered driver.** Section 4 classifies the driver by membership in the distribution’s `RECORD`, then calls the remaining case rendered. That leaves an outside-instance install with unreadable metadata and an absent manifest eligible for the rendered exemption. Require the module to resolve to the instance’s source tree before applying that exemption and refuse an unidentified driver. `docs/design/proposals/draft/0008-installable-package.md:426`, `docs/design/proposals/draft/0008-installable-package.md:444`, `docs/design/proposals/draft/0008-installable-package.md:453`.
- **Give the release tests inputs that exist when they run.** The re-gate test runs the workflow’s install steps as written. For a candidate those steps fetch a GitHub pre-release asset, but the release workflow attaches that asset only after the package suite succeeds. Define how candidate CI consumes its built wheel and where the published-asset path is tested. Also specify the upgrade fixture when the first package or the first release on a new maintenance line has no prior same-line wheel. `docs/design/proposals/draft/0008-installable-package.md:176`, `docs/design/proposals/draft/0008-installable-package.md:498`, `docs/design/proposals/draft/0008-installable-package.md:513`, `docs/design/proposals/draft/0008-installable-package.md:679`.

### Evidence notes

- I checked both affected paths in the merged history of the brief’s base and current `main`. The index had 12 prior changes and the draft path had none. I inspected the changed filenames of all 14 closed, unmerged PRs returned by GitHub. None touched either path. [Index history](https://github.com/eduralph/pdca-harness/commits/main/docs/design/proposals/README.md), [closed unmerged PRs](https://github.com/eduralph/pdca-harness/pulls?q=is%3Apr+is%3Aclosed+is%3Aunmerged).
- The docs workflow checks passed on the restored patch. The relative-link checker found 0 broken links among 724 and the ADR checker found 0 problems among 16 records. An in-memory broken-link control made the target renderer return 1. `.github/workflows/docs-check.yml:40`, `.github/workflows/docs-check.yml:59`.
- The local root and offline suites each reported one failure, the optional live test for the installed `bwrap` copy. Inside this sandbox both the binary and its directory appeared owned by `nobody`, and the existing check requires UID 0. The disposable checkout also has no release tags, so the local update cases skipped. The root suite’s rendered child sets its own environment and used its default `/tmp` fixture paths. The cited frozen run supplies the passing runtime evidence from the gate host. `template/src/pdca_harness/leaves.py:668`, `template/tests/test_leaf_sandbox_install.py:1293`, `tests/test_update_compat.py:243`, `tests/test_render_and_run.py:78`, `gate-logs/T3-suite.log:77`, `gate-logs/T3-suite.log:3881`.

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: issue 1118, draft proposal 0008 (round 4)

Lens: correctness defects the patch introduces, plus reuse and simplification. This patch is docs only: a new draft proposal and one index row. So "correctness" here means the proposed design as written. I checked every factual citation I sampled against `$PDCA_TARGET` (base `3192c44`) and each one holds:

- `config.py:773-778`, `config.py:744-751`, `config.py:903`
- `leaves.py:138-177`, `:193-200`, `:668-718`, `:6165`/`:6173`, `:8081-8088`
- `cli.py:28-40`, `doctor.py:741-753`
- `check-gates.yml.jinja:29-32`, `Makefile:24-25,77`
- `copier.yml:90-97,165-168`
- the 15 `cli_name` files (four of them role bodies), the 31 `{% %}` tags in `pdca.toml.jinja`, 45,944 driver lines and 11,797 lines in `leaves.py`

The index row in `docs/design/proposals/README.md:28` matches the shape of the 0006 row. The classification table in §2 covers every top-level entry of `git ls-tree HEAD template/` and every entry under `template/.claude`, `template/scripts` and `template/docs`.

Findings:

- NEEDS-HUMAN [impl] — The `python -m` re-gate can be shadowed by a root-level `pdca_harness/`. This breaks "the re-gate runs the build the instance reviewed". The details:
  - `docs/design/proposals/draft/0008-installable-package.md:185` runs the gates as `python -m pdca_harness.cli gates --working-tree` from the checkout root.
  - `-m` puts the current directory first on `sys.path`.
  - The layout probe at `:176-183` looks only at `src/pdca_harness/`. A tree that has `pdca_harness/__init__.py` at the repo root, plus a manifest, is therefore classed as packaged. The probe installs the wheel, and `pdca sync --check` passes, because it runs through the console script, whose `sys.path[0]` is the venv `bin/`. The gates then import the tree's own `pdca_harness`, not the digest-checked package.
  - The "running driver" test at `:448` would catch this, but it is stated only for `doctor` and before a leaf launches (`:428`). `gates` launches no leaf.

  Fix: have the shared workflow run `python -P -m pdca_harness.cli` (or `-I`). `-P` is available because `requires-python = ">=3.11"`, per `template/pyproject.toml.jinja:10`. Alternatively, have the layout probe fail on a root-level `pdca_harness/`. Section 5's **re-gate** leg (`:513-516`) should add that tree as a case.
- NEEDS-HUMAN [impl] — The proposal does not say how the move to `string.Template` handles the literal `$` already in the files it converts:
  - `docs/design/proposals/draft/0008-installable-package.md:207-212` re-templates the wrappers, bodies, the `CLAUDE.md` block and the skeletons to `string.Template` (`$project_name`).
  - Those sources already contain literal `$identifier` text: `$PDCA_WORKTREE` and `$PDCA_DO_OUTPUT` (`template/agents/builder.md.jinja:46-47`), `$CLAUDE_PROJECT_DIR` (`template/.claude/agents/builder.md.jinja:18-20`), and 24 `$`-bearing lines in `template/pdca.toml.jinja`.
  - `Template.substitute` raises `KeyError` on each of these. `safe_substitute` leaves a misspelled `$cli_nmae` in place without any error.
  - The driver also substitutes into an inline leaf's body at launch (`:203-206`). An instance-authored overlay goes through the same path, so the rule has to cover overlays too.

  Fix: pick one rule and state it, for example "every literal `$` is escaped as `$$` in package sources and overlays, and fill-in uses `substitute`", or "`safe_substitute`, plus a build check that no `$name` outside the answer set is left". The equivalence test only catches this for package files, not for overlays.
- P3 (advisory, no action required): the **Integrity** check at `docs/design/proposals/draft/0008-installable-package.md:406-409` compares only the files that `RECORD` lists. It cannot see a file *added* to the package, such as a new `pdca_harness/*.py` or a `.pth` dropped into `site-packages`, which runs at interpreter start. Today the writability row fails on every host, so this does not matter yet. It matters in the case the Open questions contemplate (`:883-888`), where the location rule alone protects the package. A one-line addition would close it: "a file under `pdca_harness/` (outside `__pycache__/`) that `RECORD` does not list fails".
- P3 (reuse): the writability and ownership test that §4 describes at `:393-398` and `:422-426` already exists as `_root_owned_unwritable` (`template/src/pdca_harness/leaves.py:668-678`), which is symlink-refusing, uid 0, not group/other-writable, and fails closed. The implementation slice should reuse it, or move it to a shared module, rather than re-derive it for `package-confinement`. This is worth a sentence in the proposal so that the slice starts from it.

I found no other correctness or reuse issues within the diff. The round-3 carry-forward items each have text in the draft: the shim and wrapper rows (`:166-167`), the bundle root in the refused set (`:386-391`), the answers-file exemption (`:559-564`) and the pre-packaged `schema` path (`:335-343`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Make the migration, drift checks, driver classification, and release matrix consistent before slicing implementation — the current draft can remove the requested Makefile, miss stale merge content, accept an unidentified driver as rendered, and require release artifacts before they exist. `docs/design/proposals/draft/0008-installable-package.md:591`, `docs/design/proposals/draft/0008-installable-package.md:279`, `docs/design/proposals/draft/0008-installable-package.md:448`, `docs/design/proposals/draft/0008-installable-package.md:498`.
- [ ] Validation — fitness-to-purpose — Decide whether package-first distribution is suitable with an administrator-owned install wherever leaves run unconfined — that changes the default operator setup and needs an explicit support stance for Windows and the continuing Copier path. `docs/design/proposals/draft/0008-installable-package.md:435`, `docs/design/proposals/draft/0008-installable-package.md:465`, `docs/design/proposals/draft/0008-installable-package.md:159`, `README.md:60`.
- [ ] The `python -m` re-gate can be shadowed by a root-level `pdca_harness/`. This breaks "the re-gate runs the build the instance reviewed". The details:
- [ ] The proposal does not say how the move to `string.Template` handles the literal `$` already in the files it converts:
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix unverifiable — patch ships no test (changed: docs/design/proposals/README.md docs/design/proposals/draft/0008-installable-package.md)
- [ ] **The brief has no default rule for a fact that has drifted since Plan.** The brief pins its facts to `origin/main` (`3192c44`), and Do must "cite path:line on the target branch for every factual claim". Several of those facts can change before Do runs:
- [ ] **The number 0008 may be taken by the time this lands.** The brief's evidence is "Numbers 0001–0007 are taken, so 0008 is the next free one" and "Open PRs: none". ADR-0018 says numbers are "never reused" (`docs/design/adr/0018-proposal-and-spec-process.md:31-32`), and the index ends at 0007 (`docs/design/proposals/README.md`, 0007 row). Criteria 1 and 4 hard-code `0008`. The ordering note lets this bundle "share any wave", so another bundle or PR could also claim 0008 before merge. The brief does not say whether Do renumbers to the next free number, which would change criteria 1 and 4, or holds. This is unlikely, but the brief should say which rule applies.
- [ ] **The template's Security impact section points at a threat model that is not in the repo, and the brief's scope does not settle it.** Criterion 2 requires the Security impact section. The template tells the author: "Which untrusted inputs from `.oss-scanner/threat_model.md` does this touch? … Update the threat model in the same change if so" (`docs/design/templates/proposal.md`, Security impact section). No such file is in the repo: `git ls-files | grep -i threat` returns nothing. This proposal clearly adds new trusted or untrusted inputs: a PyPI-published package, a release workflow with OIDC trusted publishing, and package files that live outside the instance (item 4). Scope says "the draft proposal 0008 and its index row, and nothing else", but the out-of-scope list does not name the threat model. So Do has to pick one of three courses: create or update a threat model (scope creep), cite a missing path (it is a dotfile path, so it may slip past `render_site.py --check`), or just describe the inputs as the peers do (`0006-least-privilege-agent-identity.md:1245-1251` and `0005-disposable-job-vm.md:308-314` describe them in prose and do not cite the file). The brief should state the third course explicitly: "Security impact describes the new inputs in prose, as 0005 and 0006 do; no threat-model file is created or edited in this cycle."
- [ ] **The brief says the item-2 list is complete, but it is not, so criterion 3 cannot be checked as written.** The Design section says the proposal "must classify every one" of the files the render writes, and it lists them from "`git ls-tree origin/main template/`". `template/` holds more than that list:
- [ ] **The brief does not mention that the instance files are Jinja templates, and that collides with the ADR-0008 constraint it does cite.** The agents ship as `template/.claude/agents/*.md.jinja`. They use `{{ project_name }}` (9 times), `{{ cli_name }}`, `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`. `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too. A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja for `pdca init`/`pdca sync`. So item 2 hides a design decision the brief never asks for: how the files are parameterized without Copier or Jinja. Options include `string.Template`, a re-templating pass, or a runtime config lookup instead of render-time values. The brief should add this to item 2 so the proposal makes the call or lists it as an open question.
- [ ] **Item 7 misses two facts in the same file it cites.**
- [ ] **The machine check in criterion 5 is named after a script the target does not have.** The Falsifiability and Test-file lines point to "T2 `engine/scripts/run-docs-check.sh`". The target has neither `engine/scripts/` nor any `run-docs-check` file; the only gate script is `template/engine/scripts/run-verify.sh`. The script is presumably a gate in the pdca-pdca instance, and "INTEGRATION §4" also lives in the instance, so neither can be checked from `$PDCA_TARGET`. The brief should say where the script lives, or name the target-native equivalent: `.github/workflows/docs-check.yml:41,44` (`lint_docs.py`, `render_site.py --check --out ./build`), plus the base-version checker runs at `:63-83`. Otherwise the one falsifiable criterion rests on something Check may not find.
- [ ] **A small correction of the issue is not addressed.** The issue's Why bullet says "pdca-pdca is rendered from v0.59.0". The brief corrects that to v0.60.0, citing pdca-pdca `a216e6f`, which is not visible from the target. The brief also tells Do to cite path:line on the target for every factual claim. Either let Do cite the instance commit explicitly, or drop the version number from the Motivation. As written, the two instructions conflict.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 3). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Slice is oversized: 4 build attempts (3 auto-iterates, last 3 at max effort) did not converge. Each round the reviewer found a new layer of real design gaps in a different area (schema recovery -> merge-file migration/integrity hash -> RC/confinement/shim -> Makefile wrapper deletion, stale merge content, driver identification, release-test inputs, `python -m` shadowing, `$` escaping under string.Template). A rebuild cannot fix that; split the proposal in the re-plan (`pdca-pdca split 1118`), e.g. packaging/PyPI distribution/support matrix vs. instance-owned files, init/sync/drift and migration of rendered instances, with each child brief bounding its design scope and pushing out-of-scope gaps to Open questions. Numbering: 0008 is now also claimed by open PR #1199 (per-role OS users, same index file). Re-plan must settle which proposal takes 0008 and assign this one (or its children) the next free number(s).
- By / date: Eduard Ralph / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

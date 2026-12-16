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

Review of draft proposal 0009 to distribute pdca-harness through PyPI by default, keep Copier as an explicit eject path, and define confinement, support, and release policy.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a decision-level draft and a bounded companion. Prior-art searches by draft and index path found no competing packaging proposal, and open PR #1199 uses 0008. `docs/design/proposals/README.md:27–28` |
| C2 Reproduction (red pre-fix) | N/A | This is a new proposal. Stashing the patch removed both the draft and its index entry, and the baseline docs still linted and rendered cleanly. `docs/design/proposals/README.md:28` |
| C3 Change | PASS | The patch is confined to the new draft and its index row. The changes fit the draft proposal process and preserve frozen documents. `docs/design/proposals/README.md:28`, `docs/design/adr/0018-proposal-and-spec-process.md:30–45` |
| C4 Verification (red→green) | NEEDS-HUMAN | Judge the design commitments at sign-off. The artifact-presence check went red→green, and docs checks passed on both trees. The bundle verifier returned 77 because the patch ships no behavioral test. `gate-logs/C4-verify.log:10` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | P1 — Require a continuously eligible final for every default install while an RC is on PyPI. The initial-final rule alone lets a plain install select the RC after the only final is withdrawn. `docs/design/proposals/draft/0009-installable-package.md:210–215` |
| T1 Structure | PASS | The frontmatter, seven required sections, draft status and placement after 0007 make this a correctly indexed draft. `docs/design/proposals/draft/0009-installable-package.md:1–19`, `docs/design/proposals/README.md:27–28` |
| T2 Shape | PASS | Independent lint and site audit passed on the patched tree, with 77 pages, 724 tracked relative links and zero ADR-index problems. Both frozen docs logs also show lint and link-audit passes. `gate-logs/T2-docs.log:10–16`, `gate-logs/host-ci-docs.log:10–15` |
| T3 Runtime | PASS | The frozen run passed the existing render/update and offline driver suites (61 and 4,079 cases, five driver skips). The 12 local workflow and guard tests also passed. `gate-logs/T3-suite.log:77–96`, `gate-logs/T3-suite.log:3878–3881` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The substantive T4 audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN [impl] | P1 — Align the supported platforms with required release coverage, define which gate the first package can satisfy without a previous packaged final, and correct the current workflow permission claim. `docs/design/proposals/draft/0009-installable-package.md:152–178`, `docs/design/proposals/draft/0009-installable-package.md:193–200` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether administrator-run installs and upgrades are an acceptable default for Linux and macOS operators, with Windows users continuing through Copier. This changes who can keep a package instance current. `docs/design/proposals/draft/0009-installable-package.md:123–148` |

### Findings

- **P1 — Keep the release-candidate guarantee in force after the first final.** The draft requires a final to exist before an RC reaches PyPI. It supplies no rule for removing the last eligible final while the RC remains visible. In a local index fixture with pip 26.3.1, the default resolver selected 1.0 while that final was available, then selected 1.1rc1 for both install and upgrade after the final was removed from the index. It also selected 1.1rc1 when the final remained listed but required a newer Python. Decide the ongoing publication invariant so the plain-install guarantee holds across release changes. `docs/design/proposals/draft/0009-installable-package.md:210–215`. [pip pre-release selection](https://pip.pypa.io/en/stable/user_guide/#controlling-pre-release-installation)
- **P1 — Make macOS support and the release requirement consistent.** The proposal commits to package support on macOS and requires CI to exercise every shipping path. The required matrix runs all three suites on Linux and defers macOS coverage. State whether macOS coverage is required at launch or macOS package support starts once that coverage exists. `docs/design/proposals/draft/0009-installable-package.md:152–178`
- **P1 — Give the first packaged release a satisfiable graduation gate.** Every candidate and final must run an upgrade suite whose input is an instance set up with a previous packaged final. The first candidate and final have no such predecessor. Set the first-release evidence requirement and leave fixture design to implementation. This precedes the already deferred case of an upgrade on a new release line. `docs/design/proposals/draft/0009-installable-package.md:159–174`, `docs/design/proposals/draft/0009-installable-package.md:310–319`, `docs/design/proposals/draft/0009-installable-package.md:413–418`
- **P1 — Correct the precedent for read-only release jobs.** The cited render workflow has `contents: read`, while current triage and welcome workflows grant write permissions. Limit the existing precedent to render CI so the release workflow's privilege boundary rests on an accurate baseline. `docs/design/proposals/draft/0009-installable-package.md:193–195`, `.github/workflows/render-check.yml:21–22`, `.github/workflows/triage-new-issue.yml:18–19`, `.github/workflows/welcome-first-time-contributor.yml:19–20`

### Evidence scope

- The target was the disposable snapshot of base `3192c44`. Both files matched the patch after stash and restore. The base rendered 76 pages and the patched tree rendered 77. The target's checker unit tests and docs permission-mode tests passed locally. The declared renderer dependencies were exercised locally and by both frozen docs runs. The local run used Python 3.14 and the installed renderer libraries. The proposal's future wheel, confinement behavior and publishing workflow are sign-off and graduation decisions.
- The frozen production-path scan records that there is no added test file to trace. The full T3 verdict comes from its captured root and driver suites. The disposable snapshot has no release tags, which the update suite requires. `gate-logs/C5-prod-path.log:10`, `gate-logs/T3-suite.log:77–96`, `tests/test_update_compat.py:244–248`
- For prior art, I checked merged history at the supplied base for `docs/design/proposals/README.md`, the draft directory and the exact 0009 path, and checked changed and previous file paths for all 14 closed-unmerged PRs returned by the repository search. No closed-unmerged PR touched those paths, and no prior draft covered PyPI distribution. PR #1199 is open, touches the shared index and adds 0008 for per-role OS users. The three PyPI name lookups returned 404 during review. `docs/design/proposals/README.md:19–28`, `docs/design/proposals/draft/0009-installable-package.md:182–185`. [PR #1199](https://github.com/eduralph/pdca-harness/pull/1199)

<!-- pdca:leaf-complete -->

### Advisory — code-review

# Advisory code review: proposal 0009 (docs only)

Scope: `docs/design/proposals/README.md` gets one index row, and
`docs/design/proposals/draft/0009-installable-package.md` is new. The patch changes no
code, so there are no runtime correctness or efficiency findings. The docs gates pass:
`host-ci-docs` and `T2-docs` are green, and `gate-logs/T2-docs.log` reports "link audit
OK". The index row (README.md:28) follows the 0006 row's shape and comes straight after
0007. I checked the cited facts against the target: `pyproject.toml.jinja:6/7/9/10/14/17`,
`copier.yml:13`, `:90-97`, `act.md.jinja:37-41`, `leaves.py:6288-6301`, `:668-677` and
`:694-715`, `install-leaf-sandbox.sh:36`, `install.ps1:1-14`, `render-check.yml:21-22`,
`:26`, `:49-61`, the workflow list, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4`, and §10
Q7–Q10. All of them hold. I followed the brief's severity rule: `[impl]` only for P0 or
P1.

- NEEDS-HUMAN [impl] — **P1, two decisions contradict each other (the eject vs the
  confinement verdict).** `docs/design/proposals/draft/0009-installable-package.md:138-140`
  decides that a user-writable install, which includes "an editable checkout", fails
  `doctor`'s confinement row, and that "the driver starts no model leaf from it". :113
  has the driver apply that verdict before every model leaf. Today's ejected or rendered
  instance is exactly that install. `make install` and `install.ps1` run `pip install -e .`
  into a user-owned `.venv` (`template/Makefile:16`, `:53-61`;
  `template/scripts/install.ps1:12-14`). That contradicts :147-148 ("keeps today's
  confinement"), :358 ("Nothing changes for an ejected instance") and :363 ("Existing
  rendered instances keep working unchanged"), and it would leave Windows, which is
  eject-only per :141-146, unable to run model leaves. The deferred bullet at :406-407
  ("before applying any 'rendered' exemption") assumes an eject exemption that the Design
  never decides. Fix: state in item 4 that the verdict covers the installed-package
  shape only, and that an ejected instance is judged by today's seed denial of the
  instance root. The detection mechanism can stay deferred.
- NEEDS-HUMAN [impl] — **P1, two decisions contradict each other (macOS support vs the
  release-CI invariant).** :136 and :154 decide that the package default is *supported* on
  Linux and macOS. :159 decides that "No release ships a path that its release CI did not
  exercise". But :175-178 says every suite runs on Linux only, the only runner today
  (`.github/workflows/render-check.yml:26`), and defers macOS coverage. As written, every
  release would ship a supported macOS path that CI never ran. Fix: either (a) make macOS
  unsupported or best-effort until a macOS runner joins the item-5 matrix, or (b) add
  macOS to the decided matrix and defer only the fixture shapes. Also note that
  root-ownership on macOS (`/usr/local` is often user-owned under Homebrew) is the same
  kind of platform question as Windows, Open question 2.
- P3 (advisory, no rebuild): :405 cites `leaves.py:4530-4536` for the builder's fence.
  `_fenced` starts at `template/src/pdca_harness/leaves.py:4532`, and :4530-4531 are the
  tail of `_inside`. Use `:4532-4536`.
- P3 (advisory): :134 cites `template/Makefile:77-80` for `make sandbox-install`. The
  target is :77-78, and :80 is `sandbox-uninstall`.
- P3 (advisory): :207 says "today's `v0.60.0-rc2`". The target checkout here has no tags,
  so I could not verify this. Dropping "today's" keeps it as an example and avoids
  putting a dated fact in a frozen document.

Reuse and simplification: nothing to raise. The proposal reuses `_root_owned_unwritable`
and the existing `/usr/local/lib/pdca-harness` prefix rather than inventing new ones.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Judge the design commitments at sign-off. The artifact-presence check went red→green, and docs checks passed on both trees. The bundle verifier returned 77 because the patch ships no behavioral test. `gate-logs/C4-verify.log:10`
- [ ] C5 Causal adequacy — P1 — Require a continuously eligible final for every default install while an RC is on PyPI. The initial-final rule alone lets a plain install select the RC after the only final is withdrawn. `docs/design/proposals/draft/0009-installable-package.md:210–215`
- [ ] T5 Judgment — P1 — Align the supported platforms with required release coverage, define which gate the first package can satisfy without a previous packaged final, and correct the current workflow permission claim. `docs/design/proposals/draft/0009-installable-package.md:152–178`, `docs/design/proposals/draft/0009-installable-package.md:193–200`
- [ ] Validation — fitness-to-purpose — Decide whether administrator-run installs and upgrades are an acceptable default for Linux and macOS operators, with Windows users continuing through Copier. This changes who can keep a package instance current. `docs/design/proposals/draft/0009-installable-package.md:123–148`
- [ ] **P1, two decisions contradict each other (the eject vs the confinement verdict).** `docs/design/proposals/draft/0009-installable-package.md:138-140` decides that a user-writable install, which includes "an editable checkout", fails `doctor`'s confinement row, and that "the driver starts no model leaf from it". :113 has the driver apply that verdict before every model leaf. Today's ejected or rendered instance is exactly that install. `make install` and `install.ps1` run `pip install -e .` into a user-owned `.venv` (`template/Makefile:16`, `:53-61`; `template/scripts/install.ps1:12-14`). That contradicts :147-148 ("keeps today's confinement"), :358 ("Nothing changes for an ejected instance") and :363 ("Existing rendered instances keep working unchanged"), and it would leave Windows, which is eject-only per :141-146, unable to run model leaves. The deferred bullet at :406-407 ("before applying any 'rendered' exemption") assumes an eject exemption that the Design never decides. Fix: state in item 4 that the verdict covers the installed-package shape only, and that an ejected instance is judged by today's seed denial of the instance root. The detection mechanism can stay deferred.
- [ ] **P1, two decisions contradict each other (macOS support vs the release-CI invariant).** :136 and :154 decide that the package default is *supported* on Linux and macOS. :159 decides that "No release ships a path that its release CI did not exercise". But :175-178 says every suite runs on Linux only, the only runner today (`.github/workflows/render-check.yml:26`), and defers macOS coverage. As written, every release would ship a supported macOS path that CI never ran. Fix: either (a) make macOS unsupported or best-effort until a macOS runner joins the item-5 matrix, or (b) add macOS to the decided matrix and defer only the fixture shapes. Also note that root-ownership on macOS (`/usr/local` is often user-owned under Homebrew) is the same kind of platform question as Windows, Open question 2.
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off. The artifact-presence check went red→green, and docs checks passed on both trees. The bundle verifier returned 77 because the patch ships no behavioral test. `gate-logs/C4-verify.log:10`; C5 Causal adequacy — P1 — Require a continuously eligible final for every default install while an RC is on PyPI. The initial-final rule alone lets a plain install select the RC after the only final is withdrawn. `docs/design/proposals/draft/0009-installable-package.md:210–215`; T5 Judgment — P1 — Align the supported platforms with required release coverage, define which gate the first package can satisfy without a previous packaged final, and correct the current workflow permission claim. `docs/design/proposals/draft/0009-installable-package.md:152–178`, `docs/design/proposals/draft/0009-installable-package.md:193–200`; **P1, two decisions contradict each other (the eject vs the confinement verdict).** `docs/design/proposals/draft/0009-installable-package.md:138-140` decides that a user-writable install, which includes "an editable checkout", fails `doctor`'s confinement row, and that "the driver starts no model leaf from it". :113 has the driver apply that verdict before every model leaf. Today's ejected or rendered instance is exactly that install. `make install` and `install.ps1` run `pip install -e .` into a user-owned `.venv` (`template/Makefile:16`, `:53-61`; `template/scripts/install.ps1:12-14`). That contradicts :147-148 ("keeps today's confinement"), :358 ("Nothing changes for an ejected instance") and :363 ("Existing rendered instances keep working unchanged"), and it would leave Windows, which is eject-only per :141-146, unable to run model leaves. The deferred bullet at :406-407 ("before applying any 'rendered' exemption") assumes an eject exemption that the Design never decides. Fix: state in item 4 that the verdict covers the installed-package shape only, and that an ejected instance is judged by today's seed denial of the instance root. The detection mechanism can stay deferred.; **P1, two decisions contradict each other (macOS support vs the release-CI invariant).** :136 and :154 decide that the package default is *supported* on Linux and macOS. :159 decides that "No release ships a path that its release CI did not exercise". But :175-178 says every suite runs on Linux only, the only runner today (`.github/workflows/render-check.yml:26`), and defers macOS coverage. As written, every release would ship a supported macOS path that CI never ran. Fix: either (a) make macOS unsupported or best-effort until a macOS runner joins the item-5 matrix, or (b) add macOS to the decided matrix and defer only the fixture shapes. Also note that root-ownership on macOS (`/usr/local` is often user-owned under Homebrew) is the same kind of platform question as Windows, Open question 2.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-15

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 9 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)

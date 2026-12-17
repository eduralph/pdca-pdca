<!-- pdca:split-proposal v1 -->
# Split proposal — issue 1118

## Why this slice is oversized

#1118 asks for ONE draft enhancement proposal that settles seven items. Four build attempts
(v1–v4, the last three at max effort) did not converge, and the v4 draft ran to about 880
lines. Each round the reviewer found real gaps, and each round they were in a different
area:

- v1: schema recovery;
- v2: merge-file migration and the integrity hash;
- v3: the RC version mapping, confinement and the `cli_name` shim;
- v4: the Makefile wrapper, stale merge content, driver identification, release-test
  inputs, `python -m` shadowing and `$` escaping.

Those are mechanism-level findings growing inside a design draft. A rebuild cannot fix
that. Two things can: a smaller surface per document, and a rule for how deep the design
goes.

The seven items fall on either side of one seam. That seam also divides the v4 draft into
two halves of about the same size:

- **The package itself.** The core decision (package by default, rendering kept as an
  explicit eject) and the alternatives weighed. Item 4, confinement of the installed
  package. Item 5, support shape and test matrix. Item 7, PyPI distribution: name,
  release workflow, versioning and wheel contents.
- **The instance surface.** Item 1, extension points and overlays. Item 2,
  instance-owned files, `pdca init`/`pdca sync`, the `doctor` drift check and
  parameterization without Jinja. Item 3, `pdca.toml` schema migration. Item 6,
  migration of rendered instances.

Human decisions at Plan, 2026-12-15:

- Split in two.
- Open PR #1199 (per-role OS users) keeps **0008**. These children take **0009** and
  **0010**.
- Both briefs get a design-depth rule: decisions and invariants, not procedures.
- Reviewer findings are addressed in these proposal cycles only at **P0/P1**. P2/P3
  findings stay open and are handled in the implementation slices.

## Wave sketch

- **child-1** (0009, the package) goes in wave 1.
- **child-2** (0010, the instance surface) `Depends on: child-1` and goes in wave 2.

The order has two reasons:

1. **Content.** child-2 specifies the instance side of the decision 0009 makes. It has
   to cite 0009's decision and its wheel-contents and support-shape sections, which
   exist only once wave 1 is folded.
2. **Files.** Both children add a row to the same `docs/design/proposals/README.md`
   index, so they could not share a wave anyway.

There is no file overlap with the other bundles in flight (1076, 1195–1197); these are
docs only.

<!-- pdca:child child-1 -->
# design: proposal 0009 — ship pdca-harness as a PyPI package by default, with Copier rendering kept as an explicit eject

> Child 1 of 2 of #1118, split during the Plan re-plan on 2026-12-15 after four
> non-converging attempts at one combined proposal. It writes a DRAFT enhancement
> proposal, so it uses the design-proposal brief. Its companion, proposal 0010 (child 2,
> the instance surface), builds on this one in the next wave.

- **Slug:** installable-package-proposal-core
- **Kind:** enhancement (design proposal)
- **Goal:** a draft enhancement proposal,
  `docs/design/proposals/draft/0009-installable-package.md`. It makes the core decision:
  pdca-harness is distributed as a PyPI-installable package by default, and Copier
  rendering is kept as an explicit "eject". It also settles #1118's package-side items:
  4 (confinement of the installed package), 5 (support shape and test matrix) and 7
  (PyPI distribution). The maintainer can then accept, rescope or withdraw it.
- **Success criterion:**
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
     as an open question with options. There is also one short subsection, "Instance
     surface", which says that items 1, 2, 3 and 6 are specified in the companion draft
     0010 (tracked by #1118's other sub-issue). It names, in one sentence each, the
     constraints 0009 places on them.
  4. **Index row.** A row
     `| [0009](draft/0009-installable-package.md) | … | draft | [#1118](https://github.com/eduralph/pdca-harness/issues/1118) |`
     is added to the index in `docs/design/proposals/README.md`. It uses the same number
     as criterion 1.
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
- **Falsifiability:** C4 cannot go red here, by design. The patch is docs only, so
  `engine/scripts/run-verify.sh` exits 77 `PDCA-UNVERIFIABLE`, and this instance's
  INTEGRATION §4 sends that to the human, who judges it by reading at sign-off. That is a
  known, accepted shape. The machine-checkable part, criterion 5, CAN go red on two gate
  rows of THIS instance's `pdca.toml`:
  - the gating `host-ci-docs` row, which runs the target's own
    `.github/workflows/docs-check.yml` on base + patch;
  - the advisory `T2-docs` row (`engine/scripts/run-docs-check.sh`), which runs the
    target's `lint_docs.py` and `render_site.py --check` against the patched worktree.

  Bad Obsidian syntax or a broken relative link (to an ADR, or to
  `../templates/proposal.md`) turns both red. The v1–v4 runs showed both rows pass and
  fail on this kind of patch. Criteria 1–4 and 6 are checked by reading the diff.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** wave 1. Open PR #1199 adds the 0008 row to the same index. Insert
  the 0009 row after the 0007 row; whichever PR merges second rebases a one-line
  conflict.
- **Surfaces:** data
- **Scope:** write draft proposal 0009 and its index row, and nothing else. Out of scope:
  - items 1, 2, 3 and 6 beyond the one-sentence constraints in criterion 3; they are
    0010's;
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - registering the PyPI name;
  - an ADR (ADR-0018: acceptance produces the ADR);
  - editing ADR-0007 or any accepted proposal;
  - the architecture chapters and the roadmap.
- **Design depth (human decision, Plan 2026-12-15):** the proposal states DECISIONS and
  the INVARIANT each must hold, for example "the installed package is never inside any
  leaf's write roots, and `doctor` fails closed when it cannot positively identify where
  the running driver was loaded from". It does NOT spell out procedures: no exact check
  algorithms, hash inputs, step-by-step orders, CI fixture shapes or interpreter flags.
  Mechanism questions go under Open questions, in a "Deferred to implementation" list
  with options where they are known. Aim for about 300–400 lines. A procedure written out
  step by step is a sign that this rule is broken.
- **Review severity (human decision, Plan 2026-12-15):** this cycle addresses only P0 and
  P1 findings. P2/P3 findings stay open and are handled in the implementation slices;
  raising one does not trigger a rebuild. The reviewer classifies by these definitions:
  - **P0:** the core decision cannot work as stated, or it silently breaks an accepted
    ADR: 0008 stdlib-only, 0016 instances not pinned, or 0018 the proposal process.
  - **P1:** any of these:
    - two decisions stated in the proposal contradict each other;
    - an in-scope item has no decision and no Open-question entry;
    - a security invariant (confinement, the release supply chain) is missing or
      provably unenforceable as stated;
    - a factual claim about today's harness is wrong at its cited path:line.
  - **P2/P3:** everything at the mechanism level: an algorithm detail, a step order, a
    fixture, an edge case inside a check, a reuse opportunity.
  - **Tagging, which is what controls a rebuild.** The driver auto-iterates on any
    `NEEDS-HUMAN [impl]` finding (this instance's `src/pdca_harness/assemble.py:348`). So the reviewer tags `[impl]` only
    on a P0 or P1 finding, and leads the finding with its level. A P2/P3 finding is
    reported as an advisory note: no `[impl]` tag, prefixed `P2 (deferred to
    implementation)` or `P3 (…)`.
- **Known mechanism findings, deferred (list under Open questions → Deferred to
  implementation; do not resolve):** these come from the v1–v4 reviews of the combined
  draft.
  - Confinement integrity:
    - hash only the wheel's own files, not the host-dependent installed `RECORD`
      (launcher shebang, `direct_url.json`, `INSTALLER`);
    - detect files added under `pdca_harness/` that `RECORD` does not list, such as a
      dropped `.pth`;
    - include a bundle root that sits outside the instance (`bundle_root`,
      `PDCA_BUNDLE_ROOT`) in the refused set;
    - positively identify the driver location before applying any "rendered" exemption;
    - reuse `_root_owned_unwritable` rather than re-deriving it.
  - Release and CI:
    - the shared re-gate run as `python -m` can be shadowed by a root-level
      `pdca_harness/` (`-P`/`-I`, or a layout probe);
    - candidate CI needs inputs that exist when it runs (a built wheel vs a published
      asset);
    - an upgrade fixture for the first release on a new line;
    - an initial RC must not reach plain installs.
- **Decision-level points the proposal MUST settle (P1 if absent):**
  - *Fitness to purpose.* Package-first combined with an administrator-owned install
    wherever leaves run unconfined changes the default operator setup. State the support
    stance for the default setup, for Windows (`scripts/install.ps1` exists in the
    render) and for the Copier path that continues.
  - *Version mapping invariant.* A plain `pip install` never selects a release
    candidate.
  - *Source of the version.* `template/pyproject.toml.jinja:7` is a static
    `version = "0.1.0"`. Choose tag-derived at build time or written into the release
    commit, with ADR-0008 in mind, or list it as an open question.
- **Difficulty:** low
- **External dependencies:** `docs-render deps (.venv)`
- **Test file:** none: a docs-only deliverable. C4 exits 77 by design (INTEGRATION §4).
  The machine check is the gating `host-ci-docs` row plus the advisory `T2-docs` row,
  over `docs/design/proposals/draft/0009-installable-package.md` and
  `docs/design/proposals/README.md`.
- **Citations expected:** cite path:line on the target branch for every factual claim
  about today's harness. The peer to mirror for shape, voice and frontmatter is
  `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-14`. The index
  row mirrors the 0006 row in `docs/design/proposals/README.md`.
- **Cases:** none: one path, a document. Numbering and Facts that moved cover drift.
- **Numbering:** 0008 belongs to open PR #1199, so never take it, even if it is still
  free on Do's base. Use 0009. If 0009 is taken on Do's base, take the next free number
  above it (ADR-0018: numbers are never reused), use it in the file name, the
  frontmatter and the index row, and say so in build-notes. Never hold.
- **Facts that moved:** the facts below were checked on `origin/main` `3192c44` on
  2026-12-15. If one differs on Do's base, state it as of Do's base, with its path:line.
  If a PyPI name has been registered since, item 7 makes the name an open question. A
  moved fact never blocks Do.
- **Prior-art check:**
  - Merged history of `docs/design/proposals/README.md` and `docs/design/proposals/draft/`
    has no packaging proposal; 0001–0007 are on `main`.
  - Open PR #1199 claims 0008; it is unrelated (per-role OS users).
  - No closed-unmerged PR touches the draft path.
  - The tracker has only #1118 for "pypi", "eject" or "installable package".
- **Supersedes:** none for this deliverable. The proposal must SAY that, once accepted,
  it supersedes ADR-0007 ("Distribution is a Copier template; instances concretize and
  update", `docs/design/adr/0007-copier-template-distribution.md`) in whole or in part,
  and that a superseding ADR is written at acceptance under ADR-0019.
- **Disposition hint:** new-feature

## Motivation

Every harness fix waits on a `copier update` in each rendered instance before it reaches
that instance. Act items there cannot be judged until a release is rendered in. Do not
name an instance's version: the target cannot show it.

The routing rule Act uses already separates harness machinery (`src/pdca_harness/**`,
agents, the `pdca.toml` schema, `CLAUDE.md`) from instance config values. That is close
to a package/config split.

`leaves.py` alone is about 11.8k lines (#1059, now split into #1195–#1197). That shows how
large a `copier update` diff of the driver has become.

## Design

These are the facts and constraints the proposal must reflect, checked on `3192c44`:

- **Core decision.**
  - The package is the default and eject is explicit.
  - Define an eject: the instance renders the source and owns it.
  - Say whether an ejected instance gets any update path. Today's `copier update` is the
    obvious candidate.
- **Package name and entry point.** Instances build `{{ project_slug }}-pdca-harness`
  today (`template/pyproject.toml.jinja:6`). Two more Copier answers are baked into that
  file:
  - `{{ cli_name }} = "pdca_harness.cli:main"` (`:17`; `copier.yml:94-97` says to
    namespace it per project);
  - `license = "{{ project_license }}"` (`:9`).

  One wheel has one distribution name, one console script and one licence. Decide the
  distribution name and the console script name. How a namespaced `cli_name` is provided
  on the instance side is 0010's concern; 0009 states only the constraint.
- **Item 4, confinement.**
  - Invariant: the installed package location is never inside any leaf's write roots,
    and `doctor` verifies this and fails closed.
  - This is in the spirit of #1079 and the root-owned sandbox-bin copy
    (`template/scripts/install-leaf-sandbox.sh`).
  - A user-venv install is writable by the user. Say what install location the default
    setup requires.
- **Item 5, support shape.** Package by default, eject explicit.
  - Test matrix: today's root suites (`tests/`, render + `copier update` compatibility,
    #342/#495) sit beside a package-upgrade compatibility suite. Say which suites run per
    release and on what.
- **Item 7, PyPI.**
  - Names: `pdca-harness`, `pdca_harness` and `pdca` were all unregistered on PyPI as of
    2026-12-15 (the JSON API returns 404). The import name stays `pdca_harness`.
  - Release workflow: sdist + wheel from the tag, PyPI trusted publishing (OIDC, no stored
    token), pinned actions, no persisted credentials. `.github/workflows/` has no release
    workflow today.
  - Versioning:
    - `vX.Y.Z` → `X.Y.Z`;
    - `vX.Y.0-rcN` → `X.Y.0rcN` (PEP 440 pre-release);
    - maintenance tags from `release/X.Y` publish the same way.
  - Wheel contents: the driver; the agents, hooks, commands and templates that 0010's
    `pdca init`/`pdca sync` write; and host tooling such as the sandbox installer. Name
    the classes. The file-by-file classification is 0010's.
- **Constraints to honour:**
  - ADR-0008: stdlib only, `dependencies = []`.
  - ADR-0016: instances are not pinned during the migration; say how a pinned package
    version squares with that.
  - ADR-0018: draft status, and acceptance produces an ADR.
- **Correction to carry.** #1118 says `make sandbox-install` exists "only in
  `template/Makefile:77`, not in a rendered instance". In fact `template/Makefile` is
  rendered (`copier.yml:13` `_subdirectory: template`). Argue host tooling's home on other
  grounds: a package can ship it as a CLI command without depending on Make.

## Alternatives considered

Weigh at least these three, and say why the one chosen wins:

- (a) the status quo, a Copier render plus `copier update`;
- (b) a package by default with an explicit eject (the issue's idea);
- (c) a hybrid: package the driver and render only the instance files.

## Impact & compatibility

Docs only: one new draft and one index row. `docs-immutability` allows new draft
documents and index edits.

## Open questions

The proposal leaves a point open only by listing it under its own Open questions, with
options. It must carry the "Deferred to implementation" list above.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# design: proposal 0010 — the instance surface of a packaged pdca-harness (extension points, init/sync/drift, schema migration, migration of rendered instances)

> Child 2 of 2 of #1118, split during the Plan re-plan on 2026-12-15. It is the companion
> to proposal 0009 (child 1). 0009 makes the core decision: package by default, eject
> explicit. This draft specifies what an instance holds and how it stays in step with the
> installed package. It builds in wave 2, on a base that already has 0009.

- **Slug:** installable-package-proposal-instance
- **Kind:** enhancement (design proposal)
- **Goal:** a draft enhancement proposal,
  `docs/design/proposals/draft/0010-installable-package-instance.md`. It settles #1118's
  instance-side items under 0009's decision:
  - 1: extension points instead of forks;
  - 2: the files that live in the instance, `pdca init`/`pdca sync` and the `doctor`
    drift check, including parameterization without Jinja;
  - 3: `pdca.toml` schema migration;
  - 6: migration of existing rendered instances.

  The maintainer can then accept, rescope or withdraw it together with 0009.
- **Success criterion:**
  1. **The file.** `docs/design/proposals/draft/0010-installable-package-instance.md`
     exists (see Numbering). It is built from `docs/design/templates/proposal.md` and has
     this frontmatter:
     - `type: proposal`
     - `status: draft`
     - `author: Eduard Ralph`
     - `tracking-issue: https://github.com/eduralph/pdca-harness/issues/1118`
     - `created: <DD.MM.YYYY HH:MM>`

     Its Motivation links 0009 by relative path, as the decision it builds on.
  2. **Sections.** It has the template's sections: Motivation, Design, Alternatives
     considered, Graduation criteria, Security impact, Backward compatibility and Open
     questions.
  3. **Design subsections.** The Design section has one clearly headed subsection for
     each of #1118's items 1, 2, 3 and 6. Each states a decision and the invariant it must
     hold, or names the point as an open question with options. Item 2 includes a
     classification table (see Design).
  4. **Index row.** A row
     `| [0010](draft/0010-installable-package-instance.md) | … | draft | [#1118](https://github.com/eduralph/pdca-harness/issues/1118) |`
     is added to the index in `docs/design/proposals/README.md`, directly after the 0009
     row, with the same number as criterion 1.
  5. **Docs checks.** The target's docs checkers pass on the result. These are
     `docs/publishing/tools/lint_docs.py` and `render_site.py --check`, with no dangling
     internal link, including the link to 0009.
  6. **Security impact.** It describes the new trusted and untrusted inputs in prose, as
     0005 and 0006 do: package-owned files written into the instance by `pdca sync`,
     instance overlays, and the migration's reference render. It does not cite
     `.oss-scanner/threat_model.md`, and no threat-model file is created or edited.
- **Falsifiability:** C4 cannot go red here, by design. The patch is docs only, so
  `engine/scripts/run-verify.sh` exits 77 `PDCA-UNVERIFIABLE`, and INTEGRATION §4 sends
  that to the human, who judges it by reading. Criterion 5 CAN go red on this instance's
  gating `host-ci-docs` row (the target's `.github/workflows/docs-check.yml` on base +
  patch) and on its advisory `T2-docs` row (`engine/scripts/run-docs-check.sh`). A broken
  relative link to `0009-…` turns both red, and so does an 0009 file absent from the base
  this bundle builds on. The base is this wave's folded integration branch
  (`$PDCA_VERIFY_BASE`), which carries child 1's accepted patch. Criteria 1–4 and 6 are
  checked by reading.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Depends on:** child-1
- **Ordering note:** wave 2, on top of child 1:
  - it cites 0009's decision and its wheel-contents and support-shape sections;
  - both add a row to the same `docs/design/proposals/README.md` index.
- **Surfaces:** data
- **Scope:** write draft proposal 0010 and its index row, and nothing else. Out of scope:
  - re-deciding anything 0009 decides (package vs eject, PyPI, confinement, the test
    matrix); if 0010 finds a conflict with 0009, record it under Open questions;
  - editing 0009;
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - an ADR;
  - editing ADR-0007 or any accepted proposal;
  - the architecture chapters and the roadmap.
- **Design depth (human decision, Plan 2026-12-15):** the proposal states DECISIONS and
  the INVARIANT each must hold, for example "migration never deletes or overwrites a file
  the instance changed or added, and it refuses before its first write when it would". It
  does NOT spell out procedures: no exact merge-block delimiters, hash inputs, step-by-step
  orders, escaping rules or fixture shapes. Mechanism questions go under Open questions,
  in a "Deferred to implementation" list with options where known. Aim for about 300–400
  lines. A procedure written out step by step is a sign that this rule is broken.
- **Review severity (human decision, Plan 2026-12-15):** this cycle addresses only P0 and
  P1 findings. P2/P3 findings stay open and are handled in the implementation slices;
  raising one does not trigger a rebuild. The reviewer classifies by these definitions:
  - **P0:** the instance-surface design cannot work under 0009's decision as stated, or
    it silently breaks an accepted ADR: 0008 stdlib-only, 0016 instances not pinned, or
    0018 the proposal process.
  - **P1:** any of these:
    - two decisions stated in the proposal contradict each other or 0009;
    - an in-scope item has no decision and no Open-question entry;
    - a stated invariant is provably violated by another decision in the same document;
    - a factual claim about today's harness is wrong at its cited path:line.
  - **P2/P3:** everything at the mechanism level: an algorithm detail, a step order, a
    fixture, an edge case inside a check, a reuse opportunity.
  - **Tagging, which is what controls a rebuild.** The driver auto-iterates on any
    `NEEDS-HUMAN [impl]` finding (this instance's `src/pdca_harness/assemble.py:348`). So the reviewer tags `[impl]` only
    on a P0 or P1 finding, and leads the finding with its level. A P2/P3 finding is
    reported as an advisory note: no `[impl]` tag, prefixed `P2 (deferred to
    implementation)` or `P3 (…)`.
- **Known mechanism findings, deferred (list under Open questions → Deferred to
  implementation; do not resolve):** these come from the v1–v4 reviews of the combined
  draft.
  - Parameterization: escaping a literal `$` (such as `$PDCA_WORKTREE` or
    `$CLAUDE_PROJECT_DIR`) under `string.Template`, `substitute` vs `safe_substitute`, and
    how the same rule applies to instance overlays.
  - Sync and drift:
    - the exact delimiting of merge files;
    - detecting stale package-owned merge content after an answer changes;
    - Claude wrappers that lag a changed overlay;
    - the common outputs the render ↔ package equivalence test compares.
  - Schema:
    - the range check vs the command needed to recover;
    - writing `schema = CURRENT` on migration;
    - the fix path for a pre-packaged file with no `schema` key.
  - Migration:
    - the order of the local-change check vs the first write;
    - files an instance added under a removed entry;
    - exempting `.copier-answers.yml` (`_src_path` is a documented hand-edit);
    - write collisions;
    - keeping a requested Makefile wrapper.
- **Decision-level points the proposal MUST settle (P1 if absent):**
  - *Parameterization without Jinja.* The instance files are Jinja today:
    - `template/.claude/agents/*.md.jinja` use `{{ project_name }}`, `{{ cli_name }}`,
      `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`;
    - `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too.

    A stdlib-only package (ADR-0008) cannot run Jinja. Choose `string.Template`, a
    one-time re-templating pass, or a runtime config lookup, or list it as an open
    question with those options.
  - *Schema migration.* Choose between a versioned schema with a migration command and
    strict backwards compatibility, and say what replaces Copier's three-way merge for
    files an instance edits.
  - *Migration invariant.* Migration never destroys a file the instance changed or added,
    and refuses before it writes anything when it would.
  - *Namespaced `cli_name`.* How an instance whose `cli_name` is not 0009's console script
    gets its command, within the constraint 0009 states.
- **Difficulty:** low
- **External dependencies:** `docs-render deps (.venv)`
- **Test file:** none: a docs-only deliverable. C4 exits 77 by design (INTEGRATION §4).
  The machine check is the gating `host-ci-docs` row plus the advisory `T2-docs` row,
  over `docs/design/proposals/draft/0010-installable-package-instance.md` and
  `docs/design/proposals/README.md`.
- **Citations expected:** cite path:line on the target branch for every factual claim
  about today's harness, and cite 0009 by section for every decision taken from it. The
  peer to mirror for shape, voice and frontmatter is
  `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-14`.
- **Cases:** none: one path, a document. Numbering and Facts that moved cover drift.
- **Numbering:** 0008 belongs to open PR #1199, so never take it. Use the next free
  number above child 1's proposal (0010 when child 1 took 0009). If it is taken on Do's
  base, take the next free one, use it in the file name, the frontmatter and the index
  row, and say so in build-notes. Never hold.
- **Facts that moved:** the facts below were checked on `origin/main` `3192c44` on
  2026-12-15. If one differs on Do's base, state it as of Do's base, with its path:line.
  A moved fact never blocks Do.
- **Prior-art check:** same as child 1. There is no instance-surface or migration
  proposal in the merged history of `docs/design/proposals/`. The only proposal Do will
  find on its base is child 1's 0009.
- **Supersedes:** none for this deliverable. Like 0009, at acceptance it contributes to
  the ADR that supersedes ADR-0007 in whole or in part (ADR-0019).
- **Disposition hint:** new-feature

## Motivation

0009 moves the harness into an installed package. This proposal answers what an instance
still holds and how it stays in step: which adaptations stop needing a fork, which files
the package writes and owns, how `pdca.toml` evolves without `copier update`'s merge, and
how pdca-pdca moves from a rendered instance to a packaged one. wyrd-pdca stays rendered
by choice.

## Design

These are the facts and constraints the proposal must reflect, checked on `3192c44`:

- **Item 1, extension points.** Name which adaptations become config, hooks or overlays:
  - task prompts (#1058);
  - vendor profiles, which are already data in `pdca_harness.families` and can be
    overridden via `pdca.toml [families.<name>]`;
  - role bodies (`template/agents/*.md.jinja`, included by the
    `template/.claude/agents/*.md.jinja` wrappers);
  - gate scripts (`template/engine/scripts/`, filled in by the instance).

  Say what still forces an eject.
- **Item 2, the instance files.**
  - #1118 lists `.claude/agents/*`, `.claude/hooks/*` (`builder_guard.py`,
    `handoff_guard.py`), `.claude/commands/*`, `CLAUDE.md`, `pdca.toml` and
    `docs/INTEGRATION.md`.
  - The set to classify is every top-level entry of `git ls-tree origin/main template/`
    on Do's base, plus the entries under `template/.claude/`, `template/scripts/` and
    `template/docs/`.
  - On `3192c44` the top-level entries are:
    - `.claude`, `.github`, `.gitignore.jinja`, `.pre-commit-config.yaml`,
      `.secret-guard`
    - `AGENTS.md.jinja`, `CLAUDE.md.jinja`, `CONTRIBUTING.md.jinja`, `DCO`, `LICENSE`,
      `NOTICE.jinja`, `README.md.jinja`
    - `Makefile`, `PCDA`, `agents`, `docs`, `engine`, `examples`
    - `pdca.toml.jinja`, `process`, `pyproject.toml.jinja`, `scripts`, `src`,
      `templates`, `tests`
    - the Copier answers-file template
  - A table classifies each entry, at entry level, into one of five classes:
    - package-owned, written by `pdca init`/`pdca sync`;
    - shipped inside the package;
    - instance-owned;
    - a merge of both;
    - dropped.
  - Files written conditionally on an answer or flag get their own row.
  - Describe the `doctor` drift check: the invariant that the instance's package-owned
    files match the installed version, and what it reports when they don't.
- **Item 3, schema migration.** See the decision-level point above. The rendered
  `pdca.toml` is `template/pdca.toml.jinja`.
- **Item 6, migration of rendered instances.** pdca-pdca migrates, and wyrd-pdca stays
  rendered. State the invariant (see above), what the operator runs, and how a failed
  migration is recovered. Do not script the steps.
- **Constraints to honour:**
  - ADR-0008: stdlib only.
  - ADR-0016: instances are not pinned.
  - ADR-0018: draft status, and acceptance produces an ADR.
  - 0009's decisions: cite them, do not re-decide them.

## Alternatives considered

At least these, and why the one chosen wins:

- for item 2: package-owned files written into the instance vs read from the package at
  run time;
- for item 3: a versioned schema with migrations vs strict backwards compatibility.

## Impact & compatibility

Docs only: one new draft and one index row.

## Open questions

The proposal leaves a point open only by listing it under its own Open questions, with
options. It must carry the "Deferred to implementation" list above.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.
<!-- pdca:end child-2 -->

# Design proposal — issue 1118 / installable-package-proposal

> The Plan artifact for the exception: a change that needs design buy-in before any
> implementation. The issue says so itself ("A proposal comes first; this is not a PDCA
> brief"). So this cycle's deliverable is the DRAFT proposal document in the target's own
> proposal process (ADR-0018). It is not the packaging, release workflow or `pdca init` /
> `pdca sync`: those become sliced briefs only after the proposal is accepted.
> Human decision at Plan, 2026-12-15: "option a, a design-proposal brief".

- **Slug:** installable-package-proposal
- **Kind:** enhancement (design proposal)
- **Goal:** a draft enhancement proposal,
  `docs/design/proposals/draft/0008-installable-package.md`. It proposes distributing
  pdca-harness as a PyPI-installable package by default, with Copier rendering kept as an
  explicit "eject", and it settles each of the seven points #1118 lists, so the maintainer
  can accept, rescope or withdraw it.
- **Success criterion:**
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
- **Falsifiability:** C4 cannot go red here by design: the patch is docs-only, so
  `engine/scripts/run-verify.sh` exits 77 `PDCA-UNVERIFIABLE`. INTEGRATION §4 lists that
  case as a human-only item judged by reading at sign-off, so it is a known, accepted
  shape and not a Plan-blocking gap. The machine-checkable part, criterion 5, CAN go red.
  It does so on two gate rows of THIS instance's `pdca.toml`; neither is a file in the
  target:
  - the gating `host-ci-docs` row (`engine/scripts/run-host-ci.sh`) runs the target's own
    `.github/workflows/docs-check.yml` on base + patch;
  - the advisory T2 row (`engine/scripts/run-docs-check.sh`) runs the target's
    `lint_docs.py` and `render_site.py --check` by path against the patched worktree.

  Both fail on bad Obsidian syntax or a broken link (e.g. a wrong relative link to an ADR
  or to `../templates/proposal.md`). Criteria 1–4 are
  checked by reading the diff at sign-off, and the reviewer verifies them against this
  list.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** no file overlap with 1076 / 1195–1197 (docs only), so it can share
  any wave.
- **Surfaces:** data
- **Scope:** write the draft proposal 0008 and its index row, and nothing else /
  out of scope:
  - any code, `pyproject.toml`, `copier.yml` or workflow change;
  - registering the PyPI name;
  - an ADR (ADR-0018: acceptance produces the ADR, not the draft);
  - editing ADR-0007 or any accepted proposal (immutable under `docs-immutability`);
  - the architecture chapters and roadmap.
- **Difficulty:** low
- **External dependencies:** `docs-render deps (.venv)`
- **Test file:** none — docs-only deliverable; C4 is 77 by design (INTEGRATION §4), and the
  machine check is this instance's gating `host-ci-docs` row plus its advisory T2
  `engine/scripts/run-docs-check.sh`, over
  `docs/design/proposals/draft/0008-installable-package.md` and
  `docs/design/proposals/README.md`.
- **Citations expected:** Do must cite path:line on the target branch for every factual
  claim the proposal makes about today's harness. Peer to mirror for shape, voice and
  frontmatter: `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-14`
  (a draft proposal with a tracking issue). The index row mirrors the 0006 row in
  `docs/design/proposals/README.md`.
- **Cases:** none: one path (a document). The two defaults below cover drift between Plan
  and Do: Numbering and Facts that moved.
- **Numbering:** use 0008 if it is still free on Do's base. If another proposal has taken
  it, take the next free number (ADR-0018: numbers are never reused). Use that number in
  the file name, the frontmatter and the index row, and say so in build-notes. Never hold.
- **Facts that moved:** each fact under Design below was checked on `origin/main`
  `3192c44` on 2026-12-15. If one differs on Do's base, the proposal states it as of
  Do's base, with its path:line. If a PyPI name is no longer free, item 7 makes the name
  an Open question. A moved fact never blocks Do.
- **Prior-art check (triage cycles):**
  - Merged, `git -C ../pdca-harness log --oneline origin/main -- docs/design/proposals/README.md`:
    `5381195`, `2be2db9` (0007 accepted), `3d20a3f` (0007 drafted). No packaging proposal
    exists. Numbers 0001–0007 are taken, so 0008 is the next free one.
  - Closed-unmerged PRs touching the proposals index, `copier.yml` or `pyproject.toml`:
    none.
  - Tracker: `gh search issues` for "pypi", "eject" and "installable package" finds only
    #1118 itself. #722 (dependency-change gating) is unrelated.
  - Open PRs: none.
- **Supersedes:** none for this deliverable: a draft reverses nothing. The proposal must
  SAY that, once accepted, it supersedes ADR-0007 ("Distribution is a Copier template;
  instances concretize and update", `docs/design/adr/0007-copier-template-distribution.md`)
  in whole or in part, and that a superseding ADR is written at acceptance under ADR-0019
  (supersession).
- **Disposition hint:** new-feature

## Motivation

The rendered-source model makes every harness fix wait on a `copier update` in each
instance. #1118 says pdca-pdca "is rendered from v0.59.0". The instance has since moved
to v0.60.0 (its `.copier-answers.yml` reads `_commit: v0.60.0`), and that can't be seen
from the target. So the proposal names NO version. It says a rendered instance runs
whatever release it last rendered in. This is the one fact here that can't be cited as a
target path:line, so it is dropped rather than cited. Act items there can't be judged until a release is rendered in. The routing
rule Act already uses separates harness machinery (`src/pdca_harness/**`, agents, the
`pdca.toml` schema, `CLAUDE.md`) from instance config values, and that is close to a
package/config split. #1059 (`leaves.py` at 11.8k lines, now split into #1195–#1197) shows
how large and hard to review a `copier update` diff of the driver has become.

## Design

What the proposal must contain. Do writes the prose; these are the facts and constraints it
must reflect, each checked on `origin/main` (`3192c44`):

- **Item 1, extension points.** Name which adaptations become config, hooks or overlays:
  - task prompts (#1058, open, Milestone 0.61.1);
  - vendor profiles, already data in `pdca_harness.families`, overridable via
    `pdca.toml [families.<name>]`;
  - role bodies (`template/agents/*.md`);
  - gate scripts (`template/engine/scripts/`, filled in by the instance).

  It must say what still forces an eject.
- **Item 2, files that live in the instance.** The issue lists `.claude/agents/*`,
  `.claude/hooks/*` (`builder_guard.py`, `handoff_guard.py`), `.claude/commands/*`,
  `CLAUDE.md`, `pdca.toml` and `docs/INTEGRATION.md`. The render also writes:
  - `agents/`, `templates/`, `PCDA/`, `process/` and `engine/`;
  - `scripts/` (`bootstrap-tools.sh`, `install-leaf-sandbox.sh`, `install.ps1`);
  - `Makefile`, `AGENTS.md` and `.claude/settings.json`.

  Those are examples, not the full set. The set to classify is EVERY top-level entry of
  `git ls-tree origin/main template/` on Do's base, plus every entry under `.claude/`,
  `scripts/` and `docs/`. Beyond the list above, that includes:
  - the vendored driver: `src/pdca_harness/` and `pyproject.toml.jinja`;
  - `tests/` (the root suite) and `examples/toy`;
  - `docs/fork-discipline.md.jinja` and `docs/principles.md.jinja`;
  - `README.md.jinja`, `CONTRIBUTING.md.jinja`, `LICENSE`, `NOTICE.jinja` and `DCO`;
  - `scripts/checks/` and `scripts/size-calibrate`;
  - `.github/workflows/`, `.pre-commit-config.yaml`, `.secret-guard/`, `.gitignore.jinja`
    and the Copier answers file.

  The proposal classifies each one in a table: package-owned and written by
  `pdca init`/`pdca sync`, shipped inside the package, instance-owned, a merge of both, or
  dropped. It must also describe the `doctor` check that they match the installed version.
  The reviewer checks the table against the same `ls-tree`.
- **Item 2, parameterization without Jinja.** The instance files are Jinja templates:
  - `template/.claude/agents/*.md.jinja` use `{{ project_name }}`, `{{ cli_name }}`,
    `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`;
  - `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too.

  A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja in
  `pdca init`/`pdca sync`. The proposal makes the call, or lists it as an Open question
  with these options: `string.Template`, a one-time re-templating pass, or a runtime config
  lookup in place of render-time values.
- **Item 3, `pdca.toml` schema migration.** Choose between a versioned schema with a
  migration command and strict backwards compatibility, and say what replaces Copier's
  three-way merge for files an instance edits.
- **Item 4, confinement.** The installed package location must never fall inside a leaf's
  write roots, and `doctor` verifies it, in the spirit of #1079 (open) and the root-owned
  sandbox-bin copy (`template/scripts/install-leaf-sandbox.sh`).
- **Item 5, support shape.** Package by default, eject explicitly. Say whether an ejected
  instance gets any update path, and how the test matrix changes. Today's root suites
  (`tests/`, render + `copier update` compatibility, #342/#495) sit beside a
  package-upgrade compatibility suite.
- **Item 6, migration.** The path for rendered instances: pdca-pdca migrates, and
  wyrd-pdca stays rendered by choice.
- **Item 7, PyPI.**
  - Names: `pdca-harness`, `pdca_harness` and `pdca` are all unregistered on PyPI as of
    2026-12-15 (the JSON API returns 404); the import name stays `pdca_harness`.
  - Package name today: instances currently build `{{ project_slug }}-pdca-harness`
    (`template/pyproject.toml.jinja:6`), so name what changes there.
  - Version source: `template/pyproject.toml.jinja:7` has a static `version = "0.1.0"`.
    Mapping tags to versions needs a source: either a version derived from the tag at
    build time, or a version written into the release commit. Choose one, with ADR-0008 in
    mind for build-time dependencies, or list it as an Open question.
  - Per-instance answers. `:17` `{{ cli_name }} = "pdca_harness.cli:main"` makes the
    console-script name a Copier answer, and `:9` `license = "{{ project_license }}"` does
    the same for the licence. A single wheel has one entry-point name and one licence.
    Say what happens to `cli_name` (e.g. a fixed `pdca` script, or a shim that `pdca init`
    writes) and to `project_license`.
  - Release workflow: sdist + wheel from the tag, PyPI trusted publishing (OIDC, no stored
    token), pinned actions, no persisted credentials. No release workflow exists in
    `.github/workflows/` today.
  - Versioning: `vX.Y.Z` → `X.Y.Z` and `vX.Y.0-rcN` → `X.Y.0rcN` (PEP 440 pre-release, so
    a plain install never picks a candidate, matching INTEGRATION's candidate soak).
    Maintenance tags from `release/X.Y` publish the same way.
  - Wheel contents: agents, hooks, commands, templates and host tooling such as the
    sandbox installer.
- **Constraints the proposal must honour:**
  - ADR-0008: the package stays stdlib-only, `dependencies = []`.
  - ADR-0016: instances are not pinned during the migration; say how a pinned package
    version squares with that.
  - ADR-0018: draft status, and acceptance produces an ADR.
- **Correction to carry:** #1118 says `make sandbox-install` exists "only in
  `template/Makefile:77`, not in a rendered instance". In fact `template/Makefile` is
  rendered (`copier.yml:13` `_subdirectory: template`), and pdca-pdca's own `Makefile` has
  the target. The proposal should argue host tooling's home on other grounds: a package
  can ship it as a CLI command without a Make dependency.

## Alternatives considered

The proposal must weigh at least:
- (a) the status quo, Copier render + `copier update`;
- (b) a package by default with an explicit eject (the issue's idea);
- (c) a hybrid: package the driver, render only the instance files.

It also says why the one chosen wins.

## Impact & compatibility

Docs-only in this cycle: one new draft file and one index row. Existing instances and
tests are untouched. `docs-immutability` allows new documents and index edits.

## Open questions

The proposal may leave a point open only by listing it under its own Open questions
section with the options. The brief itself leaves none to Do: the scope is the document.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a
draft PR MAY happen during the cycle (useful for CI feedback). The PR MUST NOT be
marked ready before sign-off accepts.

Plan-review response: revised in place for every finding in plan-advisory-plan-cases.md and
plan-advisory-plan-reviewer.md:
- criteria 1 and 4 gain a Numbering rule, and a "Facts that moved" default is added;
- criterion 6 fixes the Security-impact course: prose, and no threat-model file;
- item 2 now covers the full `ls-tree` inventory and the Jinja-vs-stdlib parameterization;
- item 7 now covers the version source and `cli_name`/`project_license`;
- the docs gate is named as this instance's rows (gating `host-ci-docs` + advisory T2),
  not as a target file;
- the v0.60.0 instance fact is dropped from the proposal rather than cited.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the proposal's substantive claims at sign-off under the brief's docs-only exception. The draft/index presence check changed from exit 1 to 0, and the C4 verifier exited 77 because the patch ships no test. `docs/design/proposals/README.md:28`, `gate-logs/C4-verify.log:10`; T5 Judgment — Make the schema recovery and rendered-instance migration procedures consistent before implementation is sliced. The stated range check can reject the command needed to recover, and the rendered migration places a write ahead of its local-change check. `docs/design/proposals/draft/0008-installable-package.md:188`, `docs/design/proposals/draft/0008-installable-package.md:260`; **The wheel-contents list and the build check leave out classes that the proposal itself defines.**; **`harness-sync` is described one way in section 2 and another way in Security impact.**. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — Define the common outputs the equivalence test compares and detect Claude wrappers that lag changed overlays — the proposed checks can reject the intended layouts and miss outdated instructions. `docs/design/proposals/draft/0008-installable-package.md:187`, `docs/design/proposals/draft/0008-installable-package.md:208`, `docs/design/proposals/draft/0008-installable-package.md:340`; Migration never sets up the **merge** files' package part, but the manifest and `doctor` assume it exists. `docs/design/proposals/draft/0008-installable-package.md:389-391` (Phase 2) writes the sync files, the `pdca.toml` answers and the manifest. It does nothing to `CLAUDE.md` or `AGENTS.md`, yet §3 makes them merge files with "a delimited, package-owned block" (`:147-148`, `:268-270`). A rendered `CLAUDE.md` has no such delimiters (`template/CLAUDE.md.jinja` carries no marker). The manifest stores the SHA-256 of "the package part of every merge file" (`:212-213`), so after migration `harness-sync` has nothing to hash. It would report **edited** or **missing**, which contradicts the migration test's "require `doctor` clean" (`:355-357`). Phase 3 (`:381`) also compares only sync, package and dropped files, so local edits inside these merge files are never checked. Phase 2 should rewrite the merge files into their delimited form, and Phase 3 should name how it detects local edits to them.; Phase 2 deletes whole **dropped** and **package** entries, which can silently destroy instance files that Phase 3 never compared. Phase 3 compares only the files that exist in the reference render (`0008:381-385`). Phase 2 then "removes the **package** and **dropped** entries" (`:390-391`), and `tests/` is a dropped directory (`:172`) whose own note says "An instance keeps its own tests". A test the instance added under `tests/` is not in the render, so nothing flags it, and removing the entry deletes it. The same applies to an instance-added file under `templates/` or `agents/`. Phase 3 should also report files under a removed entry that are not in the render, or Phase 2 should remove only the files the render produced.; The integrity hash in the committed manifest depends on the host, so it cannot be shared between clones. The manifest is committed with the instance (`0008:210`) and records "the SHA-256 of the installed distribution's `RECORD`" (`:214`). §4 then fails when "`RECORD` differs from the hash the manifest recorded" (`:309-312`). An installed `RECORD` lists installer-generated files whose bytes depend on the install: the console-script launcher with its venv-specific shebang, `direct_url.json` and `INSTALLER`. Two operators, or CI, installing the same version get different `RECORD` hashes, so `package-confinement` fails on every clone but the one that ran `pdca sync`. The hash should cover only the wheel's own files, for example the RECORD rows under `pdca_harness/` or the wheel's own RECORD, and the text should say so.; A migrated `pdca.toml` gets no `schema` key, so it reads as schema 1 even when its contents are a later schema. Backward compatibility says a file without `[project] schema` "reads as schema 1" and that migration "only adds the answers to `[project]`" (`0008:570-575`). It also says the rendered file "already has that release's schema" (`:572-573`). An instance that migrates at a release whose `CURRENT` is above 1 therefore holds a schema-`CURRENT` file that the driver reads as schema 1. If `OLDEST` is above 1 it is refused (`:247-249`), and the fix it is told to run, `pdca migrate`, replays steps from 1 onto keys that have already moved, so those steps "write nothing" (`:257-258`). Phase 2 should state that it writes `schema = CURRENT`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the draft’s substantive correctness under the docs-only exception — the independent presence assertion went 1→0, and the bundle verifier exited 77 because the patch ships no executable test. `brief.md:42`, `gate-logs/C4-verify.log:10`; T5 Judgment — Make the proposed release, CI, migration and confinement checks executable as specified — an initial RC can reach plain installs, the shared re-gate lacks a packaged install path, migration leaves write collisions unchecked, and a missing manifest can suppress confinement checks. `docs/design/proposals/draft/0008-installable-package.md:541`, `docs/design/proposals/draft/0008-installable-package.md:201`, `docs/design/proposals/draft/0008-installable-package.md:460`, `docs/design/proposals/draft/0008-installable-package.md:386`; The `cli_name` shim breaks the proposal's own equivalence test. §7 says that for a namespaced `cli_name`, "`pdca init` can write a one-line shim, `<cli_name>`" (`docs/design/proposals/draft/0008-installable-package.md:519-520`). But that shim is not a row in §2's classification table. The equivalence test runs every answer condition both ways and fails on "Anything else, in either tree … a file that the table does not classify" (`:196-210`). `cli_name` is a Copier answer (`copier.yml:93-97`), so a matrix with a namespaced `cli_name` fails its own test. The same applies to the Makefile wrapper that `pdca init --with-makefile` writes "as an instance file" (`:139`, `:688`) while the table classifies `Makefile` as **dropped**. Neither file is in §7's wheel contents (`:559-576`) or in the table-driven build check (`:410-415`). Give the shim and the optional Makefile wrapper their own rows (class **instance**, conditional on the answer or flag), so that the table, the build check and the equivalence test still agree.; `package-confinement` misses a bundle root that sits outside the instance. The Location rule says every non-builder role "writes into its bundle", but it refuses only "the whole instance root, every lane worktree and git directory, the shared object store, the Do output root and the temporary directory" (`:337-346`). It argues that the bundle root is "inside the instance root by default". Yet `bundle_root` can be any path: `root / paths.get("bundle_root", …)` returns an absolute value unchanged, and `PDCA_BUNDLE_ROOT` overrides it (`template/src/pdca_harness/config.py:775-778`). If an instance puts its bundles outside the root, those roles can write next to a package installed there, and this row passes. Add the resolved bundle root, after the env override, to the refused set. The row should then fail closed like the rest of it.; The migration's answers-file comparison can stop a clean instance. §6 step 3 requires every rendered file under a **dropped** entry to be unchanged (`:461-464`), and Phase 2 removes "the answers file among them" (`:482-484`). But one hand-edit to `.copier-answers.yml` is documented: rewriting a relative `_src_path` to an absolute path or the template URL (`docs/01-render-and-integrate.md:23-30`, `docs/10-upgrading-an-instance.md:39`). A reference render's answers file records the source argument that the migration passed, so it can differ from the instance's file without any local change. The answers file is the input to step 2 and is dropped anyway, so step 3 should exempt it, or at least `_src_path`, from the unchanged rule.; The fix named for a `pdca.toml` with no `schema` line can't work for the case it names first. §3 says such a file "predates the first packaged release" and names "the line that a render of the instance's own release writes" (`:295-299`). A release from before the first packaged one writes no `schema` line, so for that case the named fix produces nothing. The working path is in §6 step 1 (`:446-452`): `copier update` to a packaged release, then `pdca init --from-rendered`. Name it here, so that a pre-packaged instance whose operator runs the installed `pdca` gets a fix it can carry out.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Slice is oversized: 4 build attempts (3 auto-iterates, last 3 at max effort) did not converge. Each round the reviewer found a new layer of real design gaps in a different area (schema recovery -> merge-file migration/integrity hash -> RC/confinement/shim -> Makefile wrapper deletion, stale merge content, driver identification, release-test inputs, `python -m` shadowing, `$` escaping under string.Template). A rebuild cannot fix that; split the proposal in the re-plan (`pdca-pdca split 1118`), e.g. packaging/PyPI distribution/support matrix vs. instance-owned files, init/sync/drift and migration of rendered instances, with each child brief bounding its design scope and pushing out-of-scope gaps to Open questions. Numbering: 0008 is now also claimed by open PR #1199 (per-role OS users, same index file). Re-plan must settle which proposal takes 0008 and assign this one (or its children) the next free number(s).
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Slice is oversized: 4 build attempts (3 auto-iterates, last 3 at max effort) did not converge. Each round the reviewer found a new layer of real design gaps in a different area (schema recovery -> merge-file migration/integrity hash -> RC/confinement/shim -> Makefile wrapper deletion, stale merge content, driver identification, release-test inputs, `python -m` shadowing, `$` escaping under string.Template). A rebuild cannot fix that; split the proposal in the re-plan (`pdca-pdca split 1118`), e.g. packaging/PyPI distribution/support matrix vs. instance-owned files, init/sync/drift and migration of rendered instances, with each child brief bounding its design scope and pushing out-of-scope gaps to Open questions.
  Numbering: 0008 is now also claimed by open PR #1199 (per-role OS users, same index file). Re-plan must settle which proposal takes 0008 and assign this one (or its children) the next free number(s).
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

# design: proposal 0009 — ship pdca-harness as a PyPI package by default, with Copier rendering kept as an explicit eject

> Child 1 of 2 of #1118, split during the Plan re-plan on 2026-12-15 after four
> non-converging attempts at one combined proposal. It writes a DRAFT enhancement
> proposal, so it uses the design-proposal brief. Its companion, #1201 (child 2, planned as proposal 0010,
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
- **Falsifiability:** C4 cannot go red here, by design. The patch is docs only, so
  `engine/scripts/run-verify.sh` exits 77 `PDCA-UNVERIFIABLE`, and this instance's
  INTEGRATION §4 sends that to the human, who judges it by reading at sign-off. That is a
  known, accepted shape. The machine-checkable part, criterion 5, CAN go red on two gate
  rows of THIS instance's `pdca.toml`:
  - the gating `host-ci-docs` row, which runs the target's own
    `.github/workflows/docs-check.yml` on base + patch;
  - the advisory `T2-docs` row, which runs the target's `lint_docs.py` and
    `render_site.py --check` against the patched worktree. Its script,
    `engine/scripts/run-docs-check.sh`, belongs to THIS instance, not the target.

  Bad Obsidian syntax or a broken relative link (to an ADR, or to
  `../templates/proposal.md`) turns both red. The v1–v4 runs showed both rows pass and
  fail on this kind of patch. Criteria 1–4 and 6 are checked by reading the diff.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Ordering note:** wave 1. Open PR #1199 adds the 0008 row to the same index. Insert
  the 0009 row after the highest-numbered row on Do's base (see criterion 4). Whichever PR
  merges second rebases a one-line conflict. The companion #1201 builds on this bundle in
  wave 2, from the folded line, so its branch already carries this row.
- **Surfaces:** data
- **Scope:** write draft proposal 0009 and its index row, and nothing else. Out of scope:
  - items 1, 2, 3 and 6 beyond the one-sentence constraints in criterion 3; they belong
    to the companion (#1201);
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
    ADR: 0008 stdlib-only, or 0016 instances not pinned.
  - **P1:** any of these:
    - it breaks the ADR-0018 proposal process. ADR-0018 is `status: Proposed`
      (`docs/design/adr/0018-proposal-and-spec-process.md:4`) and is followed by
      convention, which is why a breach is P1 and not P0;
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
    wherever leaves run unconfined changes the default operator setup. Name the default
  install location (item 4): a user-writable venv does not meet the confinement invariant. State the support
    stance for the default setup, for Windows (`scripts/install.ps1` exists in the
    render) and for the Copier path that continues.
  - *Version mapping invariant.* A plain `pip install` never selects a release
    candidate.
  - *Source of the version.* `template/pyproject.toml.jinja:7` is a static
    `version = "0.1.0"`. Choose tag-derived at build time or written into the release
    commit, with ADR-0008 in mind, or list it as an open question.
  - *Build source of the published distribution.* Today the repo root has no
    `pyproject.toml`. The only one is the Copier template `template/pyproject.toml.jinja`,
    which holds unrendered Copier answers (`:6`, `:9`, `:17`), and the package source is
    under `template/src/pdca_harness/`. So "sdist + wheel from the tag" cannot run on
    today's tree. DECIDE the invariant: the published wheel is built from a tree with no
    Copier placeholders, and its metadata (name, licence, console script) is not
    per-instance. Where the build root lives can be an open question with options, for
    example a static root `pyproject.toml` or rendering at release time.
  - *Console script name.* 0009 FIXES the wheel's single console script name (one wheel
    has one script). The companion (#1201) must work within that name. It decides only
    how an instance whose `cli_name` differs gets its own command, for example a shim
    written by `pdca init` or an alias. State that constraint in "Instance surface".
- **Difficulty:** low
- **External dependencies:** `docs-render deps (.venv)`
- **Test file:** none: a docs-only deliverable. C4 exits 77 by design (INTEGRATION §4).
  The machine check is the gating `host-ci-docs` row plus the advisory `T2-docs` row,
  over `docs/design/proposals/draft/0009-installable-package.md` and
  `docs/design/proposals/README.md`.
- **Citations expected:** cite path:line on the target branch for every factual claim
  about today's harness. Cite tracker references (#1058, #1059, #1079, #1195–#1197,
  #342, #495) as issue links, not as facts about code. The peer to mirror for shape, voice and frontmatter is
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
  and that a superseding ADR is written at acceptance, following the supersession process
  in ADR-0019 ("How a frozen document is superseded", `status: Proposed`). Leave the
  successor ADR unnumbered.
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
  distribution name and the console script name. How an instance whose `cli_name` is
  namespaced gets its command is the companion's (#1201) concern. 0009 fixes the script
  name and states it as a constraint the companion must work within.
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
  - Wheel contents: the driver; the agents, hooks, commands and templates that the companion's (#1201)
    `pdca init`/`pdca sync` write; and host tooling such as the sandbox installer. Name
    the classes. The file-by-file classification belongs to the companion.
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

Plan-review response: plan-reviewer finding 1 (tracker thread not checkable from the
bundle). The brief stands: Plan checked it against the tracker on 2026-12-15 with
`gh issue view 1118`. Items 1–7 there are: 1 extension points, 2 instance files and
init/sync/doctor, 3 schema migration, 4 confinement, 5 support shape and test matrix,
6 migration of rendered instances, 7 PyPI. That matches the 4/5/7 vs 1/2/3/6 split. The
"only in `template/Makefile:77`" quote is #1118's "Why" bullet, word for word. PR #1199
("docs: proposal 0008, per-role OS users") and issue #1201 are both OPEN. The design-depth
and severity decisions are the human's, recorded in this brief at the 2026-12-15 re-plan.
Every other plan-advisory finding is addressed in place above: the companion is referred
to by issue only, the index row position rule, the three must-decide points, the build
source, the console-script ownership, ADR-0018 moved to P1, the ADR-0019 wording, the
issue-citation rule, and the instance-local `run-docs-check.sh`.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off. The artifact-presence check went red→green, and docs checks passed on both trees. The bundle verifier returned 77 because the patch ships no behavioral test. `gate-logs/C4-verify.log:10`; C5 Causal adequacy — P1 — Require a continuously eligible final for every default install while an RC is on PyPI. The initial-final rule alone lets a plain install select the RC after the only final is withdrawn. `docs/design/proposals/draft/0009-installable-package.md:210–215`; T5 Judgment — P1 — Align the supported platforms with required release coverage, define which gate the first package can satisfy without a previous packaged final, and correct the current workflow permission claim. `docs/design/proposals/draft/0009-installable-package.md:152–178`, `docs/design/proposals/draft/0009-installable-package.md:193–200`; **P1, two decisions contradict each other (the eject vs the confinement verdict).** `docs/design/proposals/draft/0009-installable-package.md:138-140` decides that a user-writable install, which includes "an editable checkout", fails `doctor`'s confinement row, and that "the driver starts no model leaf from it". :113 has the driver apply that verdict before every model leaf. Today's ejected or rendered instance is exactly that install. `make install` and `install.ps1` run `pip install -e .` into a user-owned `.venv` (`template/Makefile:16`, `:53-61`; `template/scripts/install.ps1:12-14`). That contradicts :147-148 ("keeps today's confinement"), :358 ("Nothing changes for an ejected instance") and :363 ("Existing rendered instances keep working unchanged"), and it would leave Windows, which is eject-only per :141-146, unable to run model leaves. The deferred bullet at :406-407 ("before applying any 'rendered' exemption") assumes an eject exemption that the Design never decides. Fix: state in item 4 that the verdict covers the installed-package shape only, and that an ejected instance is judged by today's seed denial of the instance root. The detection mechanism can stay deferred.; **P1, two decisions contradict each other (macOS support vs the release-CI invariant).** :136 and :154 decide that the package default is *supported* on Linux and macOS. :159 decides that "No release ships a path that its release CI did not exercise". But :175-178 says every suite runs on Linux only, the only runner today (`.github/workflows/render-check.yml:26`), and defers macOS coverage. As written, every release would ship a supported macOS path that CI never ran. Fix: either (a) make macOS unsupported or best-effort until a macOS runner joins the item-5 matrix, or (b) add macOS to the decided matrix and defer only the fixture shapes. Also note that root-ownership on macOS (`/usr/local` is often user-owned under Homebrew) is the same kind of platform question as Windows, Open question 2.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, docs checks passed on both trees, and the behavioral gate exited 77 because the draft ships no test. `gate-logs/C4-verify.log:10`, `brief.md:165`.; C5 Causal adequacy — P1 — Require a final artifact that pip can actually install wherever it can install an RC. pip selected an RC with a Python-compatible final whose wheel tag excluded the host. P1 — Apply package confinement to any executable extension loaded by the driver, since the eject rule permits leaf-writable code. `docs/design/proposals/draft/0009-installable-package.md:233`, `docs/design/proposals/draft/0009-installable-package.md:97`, `docs/design/proposals/draft/0009-installable-package.md:115`, `docs/design/proposals/draft/0009-installable-package.md:302`.; T5 Judgment — P1 — Make the graduation install wheel-only so it cannot fall back to a source build as root. P1 — Require evidence for the published sdist as well as the wheel, since the listed suites exercise the wheel and the release promises to publish tested artifacts. `docs/design/proposals/draft/0009-installable-package.md:125`, `docs/design/proposals/draft/0009-installable-package.md:337`, `docs/design/proposals/draft/0009-installable-package.md:172`, `docs/design/proposals/draft/0009-installable-package.md:212`.; **P1: two decisions contradict each other (item 4's invariant vs the item 1 constraint).**. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design commitments at sign-off — the draft-and-index check went red→green, and docs lint and link auditing passed on both trees. The bundle verifier returned 77 because the docs-only patch has no behavioral test. `gate-logs/C4-verify.log:10`; T5 Judgment — P1 — Define the trust placed in PyPI owners and maintainers. Their token-based upload rights survive OIDC registration, so the stated workflow-only claim leaves an upload path outside the tested-artifact gate. `docs/design/proposals/draft/0009-installable-package.md:205`, `docs/design/proposals/draft/0009-installable-package.md:358`, `docs/design/proposals/draft/0009-installable-package.md:367`. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Item 4 — install mode is the operator's choice, with tamper detection. Default: a user install (venv / pipx / uv). Opt-in hardened modes: a dedicated service account, or a root-owned install. In every mode the driver and `doctor` detect tampering by checking the installed files against hashes the release workflow records outside PyPI (on the GitHub release); this also closes the window for a file uploaded outside the workflow. `doctor` warns in user mode and fails closed only in the hardened modes or on a hash mismatch. The draft must say plainly that in user mode detection is not prevention: an agent that can write the venv can also change the checker. Rewrite the brief's item-4 invariant and its "a user venv does not meet the invariant" line to match. Item 7 — publishing: bind PyPI trusted publishing to a GitHub environment that only release tags can deploy to (plus maintainer approval), registered in the PyPI trusted publisher, so a branch run of the workflow cannot publish. Release-candidate invariant — narrow the "plain install never picks an RC" guarantee to removals the project controls; state that PyPI-side removal of the last final is outside it. No split — the sizer found no clean seam; keep 0009 as one proposal.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Item 4 — install mode is the operator's choice, with tamper detection. Default: a user install (venv / pipx / uv). Opt-in hardened modes: a dedicated service account, or a root-owned install. In every mode the driver and `doctor` detect tampering by checking the installed files against hashes the release workflow records outside PyPI (on the GitHub release); this also closes the window for a file uploaded outside the workflow. `doctor` warns in user mode and fails closed only in the hardened modes or on a hash mismatch. The draft must say plainly that in user mode detection is not prevention: an agent that can write the venv can also change the checker. Rewrite the brief's item-4 invariant and its "a user venv does not meet the invariant" line to match.
  Item 7 — publishing: bind PyPI trusted publishing to a GitHub environment that only release tags can deploy to (plus maintainer approval), registered in the PyPI trusted publisher, so a branch run of the workflow cannot publish.
  Release-candidate invariant — narrow the "plain install never picks an RC" guarantee to removals the project controls; state that PyPI-side removal of the last final is outside it.
  No split — the sizer found no clean seam; keep 0009 as one proposal.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

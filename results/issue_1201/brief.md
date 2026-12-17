# design: proposal 0010 — the instance surface of a packaged pdca-harness (extension points, init/sync/drift, schema migration, migration of rendered instances)

> Child 2 of 2 of #1118, split during the Plan re-plan on 2026-12-15. It is the companion
> to proposal 0009 (child 1, #1200). 0009 makes the core decision: package by default, eject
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

     Its Motivation links 0009 by relative path, as the decision it builds on. Here and
     below, "0009" means child 1's proposal AS IT EXISTS ON DO'S BASE: its actual number
     and its actual path (`draft/` or `accepted/`). If child 1 took another number, every
     reference, link and index-row position follows that number.
  2. **Sections.** It has the template's sections: Motivation, Design, Alternatives
     considered, Graduation criteria, Security impact, Backward compatibility and Open
     questions.
  3. **Design subsections.** The Design section has one clearly headed subsection for
     each of #1118's items 1, 2, 3 and 6. Each states a decision and the invariant it must
     hold, or names the point as an open question with options. Item 2 includes a
     classification table (see Design). **Must be DECIDED, never deferred:** the
     migration invariant (item 6); the `doctor` drift-check invariant (item 2: the
     instance's package-owned files match the installed version); and the classification
     table itself. Parameterization, the schema-migration choice and the namespaced
     `cli_name` may each be an open question, but only with at least two concrete options
     and a stated leaning. A bare "TBD" is a P1.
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
  patch) and on its advisory `T2-docs` row. That row's script,
  `engine/scripts/run-docs-check.sh`, belongs to THIS instance, not the target. A broken
  relative link to `0009-…` turns both red. The base is this wave's folded integration
  branch (`$PDCA_VERIFY_BASE`), which carries child 1's accepted patch. `Depends on: 1200`
  means the driver does not build this bundle until #1200 is accepted and folded. So "0009
  absent from the base" is a precondition failure, not a state the gates are meant to
  catch (see Cases). Criteria 1–4 and 6 are checked by reading.
- **Repo + branch target:** eduralph/pdca-harness @ main
- **Build base vs publish line:** these are two different things, and they do not
  contradict each other.
  - Do BUILDS on the wave's folded integration line (`$PDCA_VERIFY_BASE`), which carries
    #1200's accepted 0009.
  - At publish the driver cuts this bundle's branch from that recorded line commit and
    opens the draft PR against `main` (`publish.py`, the wave>0 `stack-base` path, #593).
    The host-CI row is pinned to that same commit. The PR's branch therefore contains
    #1200's commit: the 0009 link resolves, and the 0009 index row is already there, so
    this PR has no textual conflict with #1200's PR. Until #1200 merges, the PR also shows
    0009's change. Merge bottom-up (#1200 first) with merge commits.
  - The only index conflict is with #1199 (0008), a one-line rebase for whichever PR
    merges later.
- **Depends on:** 1200
- **Ordering note:** wave 2, on top of child 1 (#1200):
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
    it silently breaks an accepted ADR: 0008 stdlib-only, or 0016 instances not pinned.
  - **P1:** any of these:
    - it breaks the ADR-0018 proposal process. ADR-0018 is `status: Proposed`
      (`docs/design/adr/0018-proposal-and-spec-process.md:4`) and is followed by
      convention, which is why a breach is P1 and not P0;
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
    gets its command, within the constraint 0009 states. 0009 fixes the wheel's single
    script name (#1200's brief), so do not re-decide it.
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
- **Cases:** one path, a document. Numbering and Facts that moved cover drift. In
  addition:
  - *0009 absent from Do's base* (the prereq is not folded): STOP. Write no draft, and
    say so in build-notes. Never write a placeholder link. The driver's `Depends on`
    scheduling should make this unreachable.
  - *0009 under another number, or in `accepted/`:* follow its actual number and path
    (criterion 1).
  - *0009 lacks a section this brief tells Do to cite* (wheel contents, support shape,
    or a stated `cli_name` constraint): record the gap under Open questions as
    "not stated in 0009". Then settle the dependent point in 0010 anyway, as a decision
    or as options with a leaning. Do not edit 0009.
  - *Default for any state not listed here:* do not hold. Write against Do's base as it
    is, keep the index's existing shape, and record the deviation under Open questions
    and in build-notes.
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
  the ADR that supersedes ADR-0007 in whole or in part, written under the ADR-0019
  supersession process (ADR-0019 is "How a frozen document is superseded", `status:
  Proposed`; it is not the successor). Leave the successor ADR unnumbered.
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
  - The set to classify is every top-level entry of `template/` on Do's base (the
    folded integration line, i.e. `git ls-tree HEAD template/` in Do's worktree, not
    `origin/main`), plus the entries under `template/.claude/`, `template/scripts/` and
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

Plan-review response: plan-reviewer finding 1 (tracker record not in the bundle). The
brief stands: Plan checked it against the tracker on 2026-12-15 with
`gh issue view 1118`. Its "What the proposal must settle" list numbers 1 extension points,
2 instance files and init/sync/doctor, 3 schema migration, and 6 migration of rendered
instances. Those are this draft's items. Items 4, 5 and 7 (confinement, support shape,
PyPI) are #1200's. The design-depth and severity decisions are the human's, recorded in
this brief at the 2026-12-15 re-plan. Every other finding is addressed in place above:
the ADR-0019 wording, ADR-0018 moved to P1, the instance-local `run-docs-check.sh`, the
build-base vs publish-line field, the must-decide points in criterion 3, 0009 references
following its actual number and path, the Cases rules (0009 absent → stop; a missing 0009
section; a default rule), and the classification ref named as Do's base.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Review the design criteria by reading at sign-off — the independent presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no test. `gate-logs/C4-verify.log:7`, `brief.md:57`.; C5 Causal adequacy — P1 — Reconcile migration’s file-preservation rule with the required `pdca.toml` conversion. A committed customization such as a gate row makes the file differ from the reference render, so the declared migration must refuse the rewrite it promises to perform. `docs/design/proposals/draft/0010-installable-package-instance.md:148`, `docs/design/proposals/draft/0010-installable-package-instance.md:230`, `docs/design/proposals/draft/0010-installable-package-instance.md:242`, `docs/design/proposals/draft/0010-installable-package-instance.md:340`, `docs/10-upgrading-an-instance.md:34`.; T5 Judgment — P1 — Reconcile the overlay contract with the drift invariant. Editing an overlay can change the body baked into a package-owned Claude wrapper with the package version and answers fixed. The classification also grants artifact-template overlays beyond the two surfaces Item 1 allows. `docs/design/proposals/draft/0010-installable-package-instance.md:66`, `docs/design/proposals/draft/0010-installable-package-instance.md:127`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `docs/design/proposals/draft/0010-installable-package-instance.md:168`, `docs/design/proposals/draft/0010-installable-package-instance.md:403`.; P1 (two statements in the proposal contradict each other). The `templates/*.tpl` row says "a per-file overlay is item 1's" (`docs/design/proposals/draft/0010-installable-package-instance.md:156`). But item 1 decides that exactly "Two surfaces get one", role bodies and task prompts (`:66-72`), and templates are not one of them. The drift invariant (`:173-181`) then stops every model leaf on any edited P file. So an instance that has edited a template is pointed at an overlay that item 1 never defines. Fix either side in one line:. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the design contracts by reading at sign-off — the presence check turned green after restoring the patch, and the bundle verifier exited 77 because the docs-only change ships no executable regression test. `brief.md:57`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 — Reconcile drift and preservation when the last Codex answer is turned off. Drift requires the conditional `AGENTS.md` to disappear, but sync must preserve its instance-owned instructions. An allowed answer change can therefore leave every model leaf blocked. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:164`, `docs/design/proposals/draft/0010-installable-package-instance.md:176`.; T5 Judgment — P1 — Clarify whether `AGENTS.md` follows recorded answers or effective leaf routing. The target routed a Codex builder variant with all three family answers set to Claude, which excludes the file under the cited Copier rule. Effective routing can therefore change the expected asset set with all three declared drift inputs held fixed. `docs/design/proposals/draft/0010-installable-package-instance.md:126`, `docs/design/proposals/draft/0010-installable-package-instance.md:156`, `copier.yml:54`, `template/src/pdca_harness/leaves.py:2264`.. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the migration and drift guarantees by reading the proposal. Restoring the patch changed the deliverable check from exit 1 to 0, and the bundle verifier exited 77 because the docs-only patch ships no executable test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 — Define when migration can report success if an existing required gate depends on a retired file. The draft removes an unchanged stock Makefile and preserves the gate command verbatim, so a migration can succeed while leaving a previously usable `make check` gate broken. `docs/design/proposals/draft/0010-installable-package-instance.md:250`, `docs/design/proposals/draft/0010-installable-package-instance.md:261`, `docs/design/proposals/draft/0010-installable-package-instance.md:492`, `template/Makefile:94`.; T5 Judgment — P1 — Correct the security comparison with deletion of the guard file. The existing Claude builder refuses Do when the registration survives a missing guard file, while the supported guard-off rendering launches with neither. I reran both regression tests. `docs/design/proposals/draft/0010-installable-package-instance.md:364`, `template/src/pdca_harness/leaves.py:6175`, `template/tests/test_builder_sandbox_claude.py:1070`, `template/tests/test_builder_sandbox_claude.py:1230`.. Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Not oversized: docs-only, well under the split threshold. Items 1–3 reviewed clean; keep the document whole. The repeated P1s come from Item 6 migration guarantees stated more strongly than migration can check. Fix both in the draft, DECIDED, not deferred to Open questions: 1. C5, the migration success guarantee (draft ~:264-275): do not promise "never reports success" over commands migration cannot read. Either (a) narrow the guarantee to commands it actually reads (pdca.toml rows plus the text of scripts they run), with runtime-assembled commands stated as an explicit residual risk; or (b) add a post-migration check that runs the instance's required gates once and reports success only if they pass. State exactly where the guarantee stops. 2. T5, the two-driver interval (draft ~:285 and the Open question at ~:526): the refusal's way out must not have the operator point a gate at the installed `pdca` while the instance is still rendered, because that breaks 0009's one-driver invariant (0009 "Core decision"). Decide it: either migration rewrites those command references itself in the same change (a narrow, explicit exception to the preservation invariant, listed in the diff for review), or the refusal says to remove the gate and re-add it after migration is committed. General: add no new absolute guarantee. Every decided invariant must be checkable as stated, or state its limit.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Not oversized: docs-only, well under the split threshold. Items 1–3 reviewed clean; keep the document whole. The repeated P1s come from Item 6 migration guarantees stated more strongly than migration can check. Fix both in the draft, DECIDED, not deferred to Open questions:
  1. C5, the migration success guarantee (draft ~:264-275): do not promise "never reports success" over commands migration cannot read. Either (a) narrow the guarantee to commands it actually reads (pdca.toml rows plus the text of scripts they run), with runtime-assembled commands stated as an explicit residual risk; or (b) add a post-migration check that runs the instance's required gates once and reports success only if they pass. State exactly where the guarantee stops.
  2. T5, the two-driver interval (draft ~:285 and the Open question at ~:526): the refusal's way out must not have the operator point a gate at the installed `pdca` while the instance is still rendered, because that breaks 0009's one-driver invariant (0009 "Core decision"). Decide it: either migration rewrites those command references itself in the same change (a narrow, explicit exception to the preservation invariant, listed in the diff for review), or the refusal says to remove the gate and re-add it after migration is committed.
  General: add no new absolute guarantee. Every decided invariant must be checkable as stated, or state its limit.
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: One-line fix only. Items 1–3 and the rest of Item 6 are accepted as they stand; the round-4 rework (bounded migration-success guarantee, "remove before, re-add after" for broken commands) is good, so do NOT rework it. Fix the C5 P1 at the `cli_name` exemption in "Migration success (decided invariant)" → "What the move takes away" (draft ~:276-277): the claim that a console script named `pdca` is "the installed package's one console script after the move" is false on its own. The rendered install's editable `pdca` launcher stays in the instance's `.venv` (and the bootstrap PATH link) after `src/` is removed, shadows the installed package, and breaks the stock gating T4 row `pdca contribcheck`. Qualify the exemption in one line, e.g. "unless that name is `pdca` and resolves to the installed package", so the rendered `pdca` script counts as something the move takes away when it would still be picked up. Keep it consistent with the existing "Where it stops" bullet (PATH) and the Deferred `cli_name` bullet. Change nothing else in the draft or the index row. Add no new guarantee, section or open question.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  One-line fix only. Items 1–3 and the rest of Item 6 are accepted as they stand; the round-4 rework (bounded migration-success guarantee, "remove before, re-add after" for broken commands) is good, so do NOT rework it.
  Fix the C5 P1 at the `cli_name` exemption in "Migration success (decided invariant)" → "What the move takes away" (draft ~:276-277): the claim that a console script named `pdca` is "the installed package's one console script after the move" is false on its own. The rendered install's editable `pdca` launcher stays in the instance's `.venv` (and the bootstrap PATH link) after `src/` is removed, shadows the installed package, and breaks the stock gating T4 row `pdca contribcheck`.
  Qualify the exemption in one line, e.g. "unless that name is `pdca` and resolves to the installed package", so the rendered `pdca` script counts as something the move takes away when it would still be picked up. Keep it consistent with the existing "Where it stops" bullet (PATH) and the Deferred `cli_name` bullet.
  Change nothing else in the draft or the index row. Add no new guarantee, section or open question.
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

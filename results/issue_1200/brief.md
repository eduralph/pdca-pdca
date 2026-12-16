# design: proposal 0009 — ship pdca-harness as a PyPI package by default, with Copier rendering kept as an explicit eject

> Child 1 of 2 of #1118, split during the Plan re-plan on 2026-12-15. It writes a DRAFT
> enhancement proposal, so it uses the design-proposal brief. Its companion, #1201 (child 2,
> planned as proposal 0010, the instance surface), builds on this one in the next wave.
>
> **Re-plan 2026-12-16 (after `iterate-plan` at the v4 sign-off).** The v4 draft
> (`iteration-v4/patch.diff`) passed every gate. It came back to Plan for three
> decision-level calls the human made at sign-off: item 4's install mode, item 7's
> publishing authorization, and the scope of the release-candidate guarantee. The human
> also ruled **no split**: the sizer found no clean seam, so 0009 stays one proposal. This
> brief carries those decisions (marked **[re-plan 2026-12-16]**). Everything else is
> unchanged from v4. Do SHOULD start from the v4 draft and revise it, keeping what v1–v4
> already settled (see "Settled in v1–v4 — keep" below). Do not rewrite from scratch.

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
  - creating the GitHub environment or registering the PyPI name or trusted publisher;
  - an ADR (ADR-0018: acceptance produces the ADR);
  - editing ADR-0007 or any accepted proposal;
  - the architecture chapters and the roadmap.
- **Design depth (human decision, Plan 2026-12-15):** the proposal states DECISIONS and
  the INVARIANT each must hold, for example "a package file that differs from the hash
  the release recorded stops the driver in every install mode". It does NOT spell out
  procedures: no exact check algorithms, hash inputs, step-by-step orders, CI fixture
  shapes or interpreter flags. Mechanism questions go under Open questions, in a "Deferred
  to implementation" list with options where they are known. Aim for about 300–400 lines;
  v4 ran to about 510 lines, and the simpler item 4 should bring that down. A procedure
  written out step by step is a sign that this rule is broken.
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
  - **Not a P1 [re-plan 2026-12-16]:**
    - user mode's accepted residual, that a leaf able to write the venv can also rewrite
      the checker. The human decided this, and the draft states it as a residual. It is
      not "unenforceable as stated", because the draft does not claim prevention there;
    - PyPI-side removal of the last final, which the narrowed RC guarantee excludes on
      purpose.

    A finding that only re-raises either is out of this cycle. A finding that the draft
    *overclaims* beyond these limits is still a P1.
  - **P2/P3:** everything at the mechanism level: an algorithm detail, a step order, a
    fixture, an edge case inside a check, a reuse opportunity.
  - **Tagging, which is what controls a rebuild.** The driver auto-iterates on any
    `NEEDS-HUMAN [impl]` finding (this instance's `src/pdca_harness/assemble.py:348`). So
    the reviewer tags `[impl]` only on a P0 or P1 finding, and leads the finding with its
    level. A P2/P3 finding is reported as an advisory note: no `[impl]` tag, prefixed
    `P2 (deferred to implementation)` or `P3 (…)`.
- **Known mechanism findings, deferred (list under Open questions → Deferred to
  implementation; do not resolve):** these come from the v1–v4 reviews.
  - Confinement and tamper detection:
    - hash only the wheel's own files, not the host-dependent installed `RECORD`
      (launcher shebang, `direct_url.json`, `INSTALLER`);
    - detect files added under `pdca_harness/` that `RECORD` does not list, such as a
      dropped `.pth`;
    - include a bundle root that sits outside the instance (`bundle_root`,
      `PDCA_BUNDLE_ROOT`) in the refused set;
    - positively identify the driver location and install mode before applying either
      rule;
    - reuse `_root_owned_unwritable` rather than re-deriving it;
    - **[re-plan]** how the driver gets the release's hash record and when it checks.
      Options: fetched at install and stored beside the package, or fetched per check
      over `urllib` (ADR-0008). Also open: whether a stored copy lets an offline check
      succeed, and whether an attestation or signature covers the record. *The policy for
      an absent or unreachable record is decided, not deferred: see "States each decided
      invariant must cover".* **[plan-review 2026-12-16]**
    - **[re-plan]** how the driver detects which install mode and install source it is in,
      and how often it re-checks. *What happens when it cannot tell is decided: see
      "States each decided invariant must cover".* **[plan-review 2026-12-16]**
  - Release and CI:
    - the shared re-gate run as `python -m` can be shadowed by a root-level
      `pdca_harness/` (`-P`/`-I`, or a layout probe);
    - candidate CI needs inputs that exist when it runs (a built wheel vs a published
      asset);
    - an upgrade fixture for the first release on a new line;
    - how the release workflow refuses an RC upload while the name has no non-yanked
      final, and the fixture that proves it. *The policy is decided: see the RC rule in
      Item 7.* **[plan-review 2026-12-16]**
    - **[re-plan]** how the tag-only environment's settings are audited (0006 §4's
      settings auditor is one option);
    - **[re-plan, v4 P2]** item 5 ties eject support to the Python versions suite 1 runs
      (3.12 only, `.github/workflows/render-check.yml:38`), while the template declares
      `requires-python = ">=3.11"` (`template/pyproject.toml.jinja:10`). Options: add
      3.11 to the matrix, or state that suite 1 sets the support floor;
    - **[re-plan, v4 P3]** the claim that the suites "exercise the sdist too" holds only
      for the runner's own build. Word it as "the sdist is the wheel's only build input";
    - **[re-plan, v4 P3]** a `doctor` warning that an instance is behind the newest final
      reads the PyPI index. It is an optional input, so it warns and fails open when the
      index cannot be reached.
- **Decision-level points the proposal MUST settle (P1 if absent):**
  - *Fitness to purpose* **[re-plan 2026-12-16]**:
    - The default setup is a **user install** (a venv, `pipx` or `uv`), so installing and
      upgrading stay operator actions with no administrator step.
    - A dedicated service account and a root-owned install are opt-in hardened modes.
    - State the support stance for the default and hardened modes, for Windows
      (`scripts/install.ps1` exists in the render), for macOS, and for the Copier path
      that continues.
    - The stance must agree with item 5's release-CI coverage rule: no supported path that
      release CI never runs (a v1 P1).
  - *Version mapping invariant (narrowed)* **[re-plan 2026-12-16]**: nothing the project
    does, whether an upload, a yank or a deletion, ever leaves a release candidate as what
    a plain `pip install` selects. A removal PyPI makes on its own, such as of the last
    final, is outside the guarantee. The draft names it as an accepted residual and does
    not claim more. Two constraints make up the policy, and the draft DECIDES both
    **[plan-review 2026-12-16]**, because pip picks a pre-release when no non-yanked final
    satisfies the requirement:
    - the **first publication** on the PyPI name is a final, and no RC is uploaded while
      the name has no non-yanked final;
    - the project never yanks or deletes the **last non-yanked final**. A broken final is
      first superseded by a new final, and only then yanked.

    Only the enforcing mechanism and its fixture are deferred.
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
  #342, #495) as issue links, not as facts about code. The peer to mirror for shape, voice
  and frontmatter is `docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-14`.
  The index row mirrors the 0006 row in `docs/design/proposals/README.md`. **[re-plan]**
  For the publishing authorization, mirror 0006 §4, "CI privilege: enforced by settings,
  never by workflow content" (`docs/design/proposals/draft/0006-least-privilege-agent-identity.md:572-580`).
  A push runs the pushed branch's workflow, so the tag restriction must live in the
  environment's deployment settings and the PyPI publisher's environment binding, not in
  the workflow file. For what an immutable GitHub release does and does not fix (deletion
  stays possible), see the same draft at `:567-570`.
- **Cases:** none: one path, a document. Numbering and Facts that moved cover drift.
- **Numbering:** 0008 belongs to open PR #1199, so never take it, even if it is still
  free on Do's base. Use 0009. If 0009 is taken on Do's base, take the next free number
  above it (ADR-0018: numbers are never reused), use it in the file name, the
  frontmatter and the index row, and say so in build-notes. Never hold.
- **Facts that moved:** the facts below were checked on `origin/main` `3192c44` on
  2026-12-15, and again on 2026-12-16: still `3192c44`, 0009 still free, #1199 and #1201
  still open. If one differs on Do's base, state it as of Do's base, with its path:line.
  If a PyPI name has been registered since, item 7 makes the name an open question. A
  moved fact never blocks Do.
- **Prior-art check:**
  - Merged history of `docs/design/proposals/README.md` and `docs/design/proposals/draft/`
    has no packaging proposal; 0001–0007 are on `main`.
  - Open PR #1199 claims 0008; it is unrelated (per-role OS users).
  - No closed-unmerged PR touches the draft path.
  - The tracker has only #1118 for "pypi", "eject" or "installable package".
  - This bundle's own v1–v4 drafts are prior art. v4 is the base to revise.
- **Supersedes:** none for this deliverable. The proposal must SAY that, once accepted,
  it supersedes ADR-0007 ("Distribution is a Copier template; instances concretize and
  update", `docs/design/adr/0007-copier-template-distribution.md`) in whole or in part,
  and that a superseding ADR is written at acceptance, following the supersession process
  in ADR-0019 ("How a frozen document is superseded", `status: Proposed`). Leave the
  successor ADR unnumbered.
- **Disposition hint:** new-feature
- **Tracker drift [plan-review 2026-12-16]:** #1200's issue body (`notes.json`) predates
  the re-plan, and its comment thread is empty. On these points the brief supersedes the
  body, and Check grounds on the brief:
  - the user-install default, where the confinement row warns and does not fail closed;
  - the companion is referenced by issue link (#1201), never as "proposal 0010";
  - an ADR-0018 breach is P1, not P0.

  The 2026-12-16 rulings and the plan-review defaults were posted to #1200, at the
  human's request, as
  https://github.com/eduralph/pdca-harness/issues/1200#issuecomment-7757198899.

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
- **Item 4, confinement: install mode is the operator's choice, with tamper detection
  [re-plan 2026-12-16; replaces v4's administrator-owned default].**
  - *Modes.* The default is a **user install**: a venv, `pipx` or `uv`, as the operator.
    The opt-in hardened modes are a **dedicated service account** that no leaf runs as, and
    a **root-owned install**. The draft decides this; it is not an open question.
  - *Tamper detection, every mode.* The driver and `doctor` check the installed package
    files against hashes that the release workflow records **outside PyPI, on the GitHub
    release for the tag**. A mismatch fails closed in every mode: the `doctor` row fails
    and no model leaf starts. This also catches a file uploaded to PyPI outside the
    workflow: it cannot match the release's record, so the "window before an out-of-band
    upload is detected and removed" that v4 had to accept closes at first use.
  - *Confinement row, by mode.* In the hardened modes the invariant is that the installed
    package location, and any code an extension point makes the driver load (v2 P1), is
    outside every leaf's write roots and not writable by any user a leaf runs as. `doctor`
    fails closed when it cannot show that. In user mode the same row **warns** and does not
    fail.
  - *Say it plainly.* In user mode, detection is not prevention. A leaf that can write the
    venv can also change the checker, so the hash check there catches accidental or
    out-of-band changes, not a deliberate leaf. That is the accepted residual of the
    default. The hardened modes are the answer for an operator who needs prevention.
  - *Retire v4's line.* v4 said "a user-writable environment fails the invariant … no
    model leaf starts from it". That is reversed. A user install is supported and runs
    cycles.
  - *Keep v4's eject scope rule* (from the v1 P1). An ejected instance is judged by today's
    rule, in which the seeds deny the instance root to confined leaves
    (`template/src/pdca_harness/leaves.py:6288-6301`). The release hash record does not
    apply to rendered source. Say so, so the eject and item 4 do not contradict each other.
  - *Keep v2's wheel-only install* for the root-owned (and service-account) mode:
    building an sdist runs its build backend with that account's rights.
  - *States each decided invariant must cover* **[plan-review 2026-12-16]**. The draft
    states the driver's behaviour in each state below. How a state is detected is
    mechanism and stays deferred.
    - **Hash record (all modes).** A *mismatch*, an *absent* record (no record on the
      release, or the release deleted), an *unreachable* record (offline, API failure) and
      an *unverifiable* record all fail closed in every mode. A package that cannot be
      proved to match is not trusted, which mirrors the target's
      `_root_owned_unwritable` ("Any error ⇒ False: an unprovable path is not trusted",
      `template/src/pdca_harness/leaves.py:668-670`). The draft must say why this differs
      from the `doctor` warning about an outdated version, which fails open. That warning
      reads an optional freshness input; the hash record is a trust input. Whether a copy
      stored at install time lets an offline check pass is mechanism.
    - **Trust anchor.** The record lives on a GitHub release that the tag-bound workflow
      creates, and that release is **immutable**. 0009 requires this itself and does not
      rely on draft 0006 being accepted: 0006 is a draft
      (`docs/design/proposals/README.md:26`), and a mutable release's assets can be
      replaced with `Contents: write` (`0006-least-privilege-agent-identity.md:559-561`).
      The "closes at first use" claim is bounded to the threat stated in criterion 6.
      Whether an attestation also covers the record is mechanism.
    - **Install source.** Tamper detection applies to an install of a published release
      (the PyPI wheel). Any other source has no release record and is treated **as an
      eject**: an editable or source-checkout install (how contributors and the target's
      own `tests/` run), or a wheel or sdist built locally. It is judged by today's
      seed-denial rule, and `doctor` reports it as an unverified source in a WARN row.
      A source the driver cannot positively identify fails closed.
    - **Install mode.** An install counts as hardened only when `doctor` positively
      verifies the hardened properties. Without a hardened declaration, it is user mode
      and the confinement row warns. If the operator *declared* a hardened mode and
      `doctor` cannot verify it, it fails and is never quietly downgraded to the user-mode
      warning. One example is a service-account install whose venv a leaf user can write.
      The user-mode confinement WARN is an ordinary WARN row, so `doctor --strict`
      escalates it like any other (`template/src/pdca_harness/doctor.py:38`).
  - This is in the spirit of #1079 and the root-owned sandbox-bin copy
    (`template/scripts/install-leaf-sandbox.sh`).
- **Item 5, support shape.** Package by default, eject explicit.
  - Test matrix: today's root suites (`tests/`, render + `copier update` compatibility,
    #342/#495) sit beside a package-upgrade compatibility suite. Say which suites run per
    release and on what.
  - Re-check v4's platform stance against the new user-mode default. A user install can
    run on macOS and Windows, but the rule "no release ships a path its release CI did not
    exercise" still decides what is *supported*. Keep the two consistent.
- **Item 7, PyPI.**
  - Names: `pdca-harness`, `pdca_harness` and `pdca` were all unregistered on PyPI as of
    2026-12-15 (the JSON API returns 404). The import name stays `pdca_harness`.
  - Release workflow: sdist + wheel from the tag, PyPI trusted publishing (OIDC, no stored
    token), pinned actions, no persisted credentials. `.github/workflows/` has no release
    workflow today.
  - **Publishing authorization [re-plan 2026-12-16].** The publishing job runs in a GitHub
    environment whose deployment rule admits only release tags, with a maintainer's
    approval required. The PyPI trusted publisher is registered with that environment
    name. A same-repository branch run of the workflow therefore cannot publish. The
    repository and the workflow filename alone do not establish that, which was v4's P1
    (see PyPI's
    [trusted-publisher security model](https://docs.pypi.org/trusted-publishers/security-model/#github-actions)).
    The control lives in settings, not in the workflow file (0006 §4).
  - **Hash record.** The same tag-bound workflow writes the per-release hash record that
    item 4 checks onto the GitHub release, which is immutable (see "States each decided
    invariant must cover"). State what this record is trusted for and its limits; 0006
    `:567-570` covers what immutability does not prevent (deletion, editable notes).
  - Keep v3's decision on PyPI collaborators: they never upload and hold no upload token.
  - Versioning:
    - `vX.Y.Z` → `X.Y.Z`;
    - `vX.Y.0-rcN` → `X.Y.0rcN` (PEP 440 pre-release);
    - maintenance tags from `release/X.Y` publish the same way.
  - The RC invariant is in the narrowed form above, including its two decided
    constraints: the first publication is a final, and the last non-yanked final is never
    yanked or deleted.
  - Wheel contents: the driver; the agents, hooks, commands and templates that the
    companion's (#1201) `pdca init`/`pdca sync` write; and host tooling such as the sandbox
    installer. Name the classes. The file-by-file classification belongs to the companion.
- **Constraints to honour:**
  - ADR-0008: stdlib only, `dependencies = []`. This includes fetching and checking the
    hash record.
  - ADR-0016: instances are not pinned during the migration; say how a pinned package
    version squares with that.
  - ADR-0018: draft status, and acceptance produces an ADR.
- **Correction to carry.** #1118 says `make sandbox-install` exists "only in
  `template/Makefile:77`, not in a rendered instance". In fact `template/Makefile` is
  rendered (`copier.yml:13` `_subdirectory: template`). Argue host tooling's home on other
  grounds: a package can ship it as a CLI command without depending on Make.

## Settled in v1–v4 — keep (do not regress)

Each of these was a P1 in an earlier round. The v4 draft resolves it, so carry it forward:

- **v1:**
  - the eject is judged by today's seed-denial rule, not the package verdict;
  - macOS (and Windows) are not *supported* for the package while release CI does not
    cover them;
  - a defined first-release gate, with no previous packaged final;
  - the correct workflow-permission claim (only `scorecard.yml` and
    `triage-priority.yml` hold `id-token: write` today).
- **v2:**
  - confinement covers extension code the driver loads;
  - wheel-only installs for privileged modes;
  - evidence for the published sdist as well as the wheel;
  - a final installable wherever a candidate is, within the narrowed guarantee.
- **v3:** PyPI collaborators are trusted parties, never upload, and hold no upload
  tokens.

## Alternatives considered

Weigh at least these three, and say why the one chosen wins:

- (a) the status quo, a Copier render plus `copier update`;
- (b) a package by default with an explicit eject (the issue's idea);
- (c) a hybrid: package the driver and render only the instance files.

**[re-plan]** For item 4, also name the rejected alternative: an administrator-owned
install as the default (v4). Say why the operator's choice of mode plus tamper detection
was preferred: upgrades stay operator actions, and the default works without `sudo`.
For the RC rule, name the rejected alternative of keeping RCs off public PyPI.

## Impact & compatibility

Docs only: one new draft and one index row. `docs-immutability` allows new draft
documents and index edits.

## Open questions

The proposal leaves a point open only by listing it under its own Open questions, with
options. It must carry the "Deferred to implementation" list above.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response (2026-12-16)

Plan-review response: plan-cases F1 (no rule where deferral meets a DECIDED point) is addressed by the "Policy vs mechanism" rule under criterion 3, including a default for states the draft does not name. F2 (hash-record states), F3 (install source) and F4 (install mode undetermined, `--strict`) are addressed by the new "States each decided invariant must cover" block in Item 4. F5 (first RC) is addressed by two decided RC constraints, and the deferred entry now covers only the mechanism.
Plan-review response: plan-reviewer F1 (first RC / last final) is addressed in the same way as plan-cases F5. F2 (trust anchor) is addressed: 0009 itself requires an immutable, tag-created release, and the "closes at first use" claim is bounded in criterion 6. F3 (missing record) is addressed: it fails closed in every mode, and the brief says why the `doctor` freshness warning still fails open.
Plan-review response: plan-reviewer F4 (tracker drift) is addressed. The new "Tracker drift" field says the brief supersedes #1200's body on those three points. At the human's request, the rulings were then posted to #1200 (issuecomment-7757198899).
Plan-review response: the new policies are Plan defaults derived from the human's 2026-12-16 rulings, marked **[plan-review 2026-12-16]**: fail closed on an unprovable record, a non-release source treated as an eject, hardened mode only when verified, and the first publication is a final. The human can override any of them at sign-off.

## Iteration 5 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 4): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the written design against the brief — the C4 verifier exited 77 because the docs-only patch ships no behavioral test. `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`; C5 Causal adequacy — P1 Define the fail-closed outcome when the hash record's origin in the approved tag workflow cannot be established — the exception for anyone who can create a release lets an immutable record enter the trust boundary without that approval. `docs/design/proposals/draft/0009-installable-package.md:129`, `docs/design/proposals/draft/0009-installable-package.md:216`, `docs/design/proposals/draft/0009-installable-package.md:407`; T5 Judgment — P1 Set one sdist graduation requirement — the draft requires both published files to have been installed by the suites while explicitly deferring whether the sdist is installed. This changes the evidence required before the first release can graduate. `docs/design/proposals/draft/0009-installable-package.md:362`, `docs/design/proposals/draft/0009-installable-package.md:523`; **P1 (two decided rules contradict for one state).** Take a declared hardened install whose source is not the published wheel, for example a wheel built locally and installed root-owned. Two rules in the draft give it different verdicts:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v5/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 5): rebuilding for the implementation-level findings — C4 Verification (red→green) — Judge the written design against the brief at sign-off — the delivery assertion passed after restoration and the behavioral verifier exited 77 for the docs-only patch. `brief.md:98`, `gate-logs/C4-verify.log:7`, `gate-logs/C4-verify.log:10`.; C5 Causal adequacy — P1 Define the install-source verdict for the approved release wheel in CI before upload — the hardened modes require a published PyPI wheel, but PyPI upload waits for those same modes to pass suite 2. `docs/design/proposals/draft/0009-installable-package.md:139`, `docs/design/proposals/draft/0009-installable-package.md:147`, `docs/design/proposals/draft/0009-installable-package.md:193`, `docs/design/proposals/draft/0009-installable-package.md:220`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

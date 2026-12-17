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

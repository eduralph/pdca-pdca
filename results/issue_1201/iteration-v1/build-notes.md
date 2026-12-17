# Build notes — issue 1201, draft proposal 0010 (instance surface)

## What was built

- New: `docs/design/proposals/draft/0010-installable-package-instance.md` (about 420 lines; roughly
  40 of them are the classification table and the "Deferred to implementation" list).
- Edited: `docs/design/proposals/README.md`. One index row is added directly after the 0009 row
  (README.md:28 on the base, so the new row is at :29).

No code, `pyproject.toml`, `copier.yml`, workflow, ADR, 0009 or threat-model file is touched.

## Preconditions checked on Do's base

The base is the worktree HEAD `8093bb7` ("pdca-integrate: issue_1200"), on top of `d8e5086` (draft 0009).

- **0009 is present** at `docs/design/proposals/draft/0009-installable-package.md`, with
  `status: draft`, number 0009 and its index row at README.md:28. The "0009 absent → STOP" case
  does not apply. Every link goes to `0009-installable-package.md` (relative, in `draft/`).
- **Numbering:** 0010 is free (`draft/` holds 0003–0006 and 0009, `accepted/` holds 0001, 0002
  and 0007). 0008 is left to #1199.
- **0009 sections the brief has me cite:** all of them exist. They are "Core decision", "Item 4"
  including "Fitness to purpose", "Item 5" (the support shape and test matrix), "Wheel contents",
  "Package identity" (one console script `pdca`, 0009:69-74) and "Instance surface" (0009:348-368,
  one constraint per item). No "not stated in 0009" gap was needed.
- **Facts that moved:** `git ls-tree HEAD template/` matches the brief's `3192c44` list exactly,
  including the answers-file template `template/{{ _copier_conf.answers_file }}.jinja`.

## Decisions taken in the draft, and why

- **Organising rule (Design preamble).** A file that a model, a vendor CLI, a gate or a human reads
  at an instance path is written into the instance; code that only the driver loads ships inside
  the package. Grounding:
  - Claude Code discovers agents by walking up from its cwd (`leaves.py:8066-8081`).
  - Inline families read `agents/<name>.md` from the instance root (`leaves.py:150-157`).

  This rule drives the classification and the "written vs read at run time" alternative.
- **Item 1.** Three kinds of extension point: config, overlays and instance code.
  - Config: `[families.<name>]` already exists (`families.py:9-15`, `config.py:536-539`, `:975-976`).
  - Overlays: role bodies and the #1058 task prompts. An overlay adds by default; a named
    replacement is allowed but shows as a doctor WARN.
  - Instance code: `engine/` and `bootstrap-tools.d/` are already the instance's own; `pdca_ext/`
    is held to 0009's confinement row.
  - The guards are explicitly not overlayable. An instance-settings hook already refuses Do
    (`leaves.py:5447-5449`).
  - What forces an eject: control-flow or driver changes, guard changes, and the platforms 0009
    marks unsupported.
- **Item 2.**
  - The five-class table covers every top-level `template/` entry and the sub-entries the brief
    named. Conditional rows are split out (copier.yml:33-54).
  - **Templates are P, not S**, to agree with 0009 "Wheel contents", which says `init`/`sync` write
    templates. I first had them as S. I changed this to avoid a P1 "contradicts 0009" and recorded
    the residual risk as Open question 5.
  - The drift-check invariant is decided: byte-identical to what `sync` would write for the
    recorded answers. A drift fails doctor and stops model leaves, which mirrors 0009's tamper row.
    The sync no-clobber invariant is decided too.
  - Parameterization is left an Open question (1) with three options and a leaning of (b)+(a).
    The decided invariant is that output is a pure function of (version, recorded answers), and
    that the answers live in `pdca.toml`.
- **Item 3.** I decided on a versioned schema with a migration command, with additive-only
  releases keeping the number. Rationale: today's loader already defaults every key
  (`config.py:630-690`), so strict backwards compatibility stays the common case.
  - Invariants: fail closed on an unknown or too-old schema; a migration touches only its named
    keys; the package owns no lines in `pdca.toml`.
  - Merge files are split by ownership, so no three-way merge is needed.
  - The schema number's form is Open question 2.
- **Item 6.** The migration invariant is decided, defined against the reference render (template
  at the recorded release plus the recorded answers).
  - The operator's command is described by three properties, explicitly not an order (the
    check-vs-write order is in the deferred list):
    1. it refuses on a dirty tree;
    2. it refuses, listing the files, on a changed file it would touch;
    3. otherwise it leaves a reviewable working-tree diff.
  - Recovery: the clean-tree rule guarantees a pre-migration commit.
  - Copier is run as an external tool for the reference render (ADR-0008 allows subprocess
    tools; 0009 cites `0008:21-22`).
- **Namespaced `cli_name`** is Open question 3, with options (a) plain `pdca` found by cwd
  (`config.py:1038-1047`), (b) a shim (`cli.py:28-40` takes the name from argv[0]) and (c) an alias.
  It leans to (a), with (b) for side-by-side versions. The wheel's script name is not re-decided.
- **Security impact** is prose only and covers the three inputs the brief names. It does not
  mention `.oss-scanner/threat_model.md`, although the template's prompt text references it.

## Deviations and things to watch at sign-off

- **Length:** about 420 lines against the 300–400 target. The table rows are long by nature; I
  kept the prose to decisions and invariants.
- **The table rows are wider than 92 columns.** This matches the existing README index table;
  `lint_docs.py` passes.
- **Possible P2 the reviewer may raise:** the drift row "starts no model leaf" is a strong choice.
  It makes `INSTANCE DELTA`-style edits impossible on a package instance, so they must become
  overlays. That is deliberate, but the human may want WARN instead.

## Verification

There is no test file: the brief says docs-only, and C4 exits 77 by design.

- **Docs checks**, through this instance's runner `engine/scripts/run-docs-check.sh` (it mirrors
  the target's `docs-check.yml` legs, `lint_docs.py` and `render_site.py --check`):
  `PDCA-EVIDENCE: docs lint clean, site render + link audit clean`.
- **The target's** `python3 -I -m unittest discover -s .github/docs-check`: 6 tests OK.
- **Refutation (criterion 5 can go red):** I temporarily changed the 0009 link to
  `0099-installable-package.md` and re-ran the runner. It reported
  `render_site: ERROR dangling link … 0010-installable-package-instance.html -> 0099-installable-package.md`
  and `link audit FAILED (rc 1)`. I then restored the file and the run was clean again.
- **Self-refutation questions:**
  - (a) Genuine red? Yes for criterion 5: the broken-link run above went red.
  - (b) Production path? Yes: the target's own checkers, run on the worktree.
  - (c) Fixture includes the fault? Yes: the link audit rendered 0010 itself (78 pages), and the
    injected dangling link was caught in that page.

  Criteria 1–4 and 6 are by-reading only.
- **Patch:** `git apply --check` passes forward on a clean extract of HEAD, and in reverse on the
  worktree.

## Commit hooks

The target's `.pre-commit-config.yaml` has two hooks: `forbid-machine-local-files` and gitleaks.

- `pre-commit run --files …` could not initialise gitleaks: the sandbox proxy refused the fetch
  of `github.com/gitleaks/gitleaks`. I did not work around this.
- The two changed files are Markdown with no credentials, and neither path matches the
  machine-local pattern, so neither hook should reject them. This is a hook that couldn't run,
  not a missing build dependency of the slice, so no NEEDS-HUMAN marker is raised.
- At publish, the hooks run with network access.

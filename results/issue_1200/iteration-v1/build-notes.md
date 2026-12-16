# Build notes — issue 1200 (draft proposal 0009, installable package)

Base: `eduralph/pdca-harness@main` at `3192c44`, the same commit the brief's facts were
checked on, so no fact moved.

## What the patch does

- New `docs/design/proposals/draft/0009-installable-package.md` (418 lines), built from
  `docs/design/templates/proposal.md`, with frontmatter and voice modelled on
  `draft/0006-least-privilege-agent-identity.md:1-14`.
- One index row in `docs/design/proposals/README.md`, placed after the 0007 row (`:28`).
  0007 is the highest-numbered row on this base, because #1199 (0008) has not merged.

**Numbering:** 0009 was free on the base (draft/ holds 0003–0006, accepted/ holds 0001,
0002 and 0007). 0008 was not taken, as the brief requires.

## How each success criterion is met

1. Frontmatter: `type: proposal`, `status: draft`, `author: Eduard Ralph`, tracking issue
   #1118, `created: 15.12.2026 13:16`.
2. The template's seven sections are all present, with the template's headings.
3. Design has these subsections:
   - "Core decision" (package by default, what an eject is, the eject's update path being
     `copier update`, the partial supersession of ADR-0007 via ADR-0019, and the package
     identity `pdca-harness` / `pdca_harness` / `pdca` / Apache-2.0);
   - "Item 4: confinement" (the invariant is DECIDED, the default location
     `/usr/local/lib/pdca-harness/` is administrator-owned, and the stance on Linux/macOS,
     user-writable installs, Windows and the Copier path is stated);
   - "Item 5" (the support shape and three suites per release);
   - "Item 7" (names; the OIDC workflow's invariants; the version table; the RC invariant
     is DECIDED and covers the initial-RC case; the version is written into the release
     commit and checked against the tag; the build-source invariant; the three wheel
     classes; the Makefile correction);
   - "Constraints this design keeps" (ADR-0008, 0016 and 0018);
   - "Instance surface" (#1201 is cited only by its issue link, with one constraint each
     for items 1, 2, 3 and 6, and the `pdca` script constraint under item 2).

   All three must-decide points are decided in Design, not in Open questions.
4. The index row matches the shape the brief asks for.
5. The docs checks are below.
6. Security impact covers the PyPI package, the OIDC release workflow and the package files
   outside the instance, in prose as in 0005/0006. `.oss-scanner/threat_model.md` is not
   cited, and no threat-model file is touched.

The "Deferred to implementation" list carries every known mechanism finding the brief
lists, with the options it names.

## Citations, verified on the base

- `template/pyproject.toml.jinja:6,7,9,10,14,17`
- `copier.yml:13` and `:90-97` (the brief cites `94-97`; the namespacing comment starts at
  `:90`)
- `template/Makefile:16,53-61,77-80`
- `template/scripts/install-leaf-sandbox.sh:36`
- `template/scripts/install.ps1:1-14`
- `template/src/pdca_harness/leaves.py:664,668-677,694-715,4530-4536,6288-6301`
- `leaves.py` is 11,797 lines
- `.github/workflows/render-check.yml:21-22,26,49-53,56-61`
- `template/agents/act.md.jinja:37-41`
- `docs/design/adr/0016-strangler-migration.md:27,34-36`
- `0018-proposal-and-spec-process.md:4`
- architecture §10 Q1, Q7–Q10

## Decisions I took that the brief left open (for the human to weigh)

- **Console script `pdca`.** It is the `cli_name` default today (`copier.yml:97`).
- **Default location** under `/usr/local/lib/pdca-harness/`. I reused the root-owned
  prefix the sandbox installer already owns. The sub-path is an open question.
- **Windows: eject only.** Confinement is defined on POSIX ownership.
- **Version written into the release commit**, not derived from the tag. This needs no
  build requirement, and a mismatch with the tag fails closed.
- **Enforcement:** both `doctor` (a required row) and the leaf launcher refuse when the
  confinement check fails. This goes slightly beyond the brief's "doctor fails closed",
  mirroring `sandbox_bin_dir`.
- **ADR-0016:** the default tracks the newest final release, and `doctor` warns when an
  instance is behind. Whether that warning should be required is open question 4.

## Ruled out

- Linking the companion by file or number. The brief forbids it, because the file would
  dangle.
- Linking code paths (outside `docs/`). I used inline code instead, as 0005 and 0006 do,
  so no relative link can dangle.

## Length

The draft is 418 lines, a little above the brief's 300–400 target. Most of the extra is
the Deferred-to-implementation list and the Security impact section, which the brief
requires. No section spells out a step-by-step procedure.

## Verification

There is no test file: the deliverable is docs only (brief "Test file: none"). C4 exits 77
`PDCA-UNVERIFIABLE` by design, and the human judges criteria 1–4 and 6 by reading.

The machine-checked part (criterion 5) was run through the instance's own T2 script,
`engine/scripts/run-docs-check.sh`, with `PDCA_WORKTREE` set to the worktree:

```
lint_docs: OK
render_site: wrote 77 page(s) … link audit OK
PDCA-EVIDENCE: docs lint clean, site render + link audit clean
```

I also ran the target's `.github/docs-check/docs_links.py` (`724 relative links … 0
broken`) and `adr_index.py` (`0 problems`), with the new file intent-added so that it
counts as tracked. `git diff --check` is clean.

## Refute-your-own-test

- **(a) Genuine red?** Not applicable: there is no test, by the brief's design. The docs
  gates can go red: a `[[wikilink]]` or a broken relative link (for example a wrong
  `../../adr/…` path) fails `lint_docs` or the link audit. I demonstrated this: with `See [[ADR-0007]].`
  planted at line 419, `lint_docs.py` exited 1 (`Obsidian wikilink`). With the line
  removed, it exited 0.
- **(b) Production path?** Yes. The checks ran the target's own `lint_docs.py`,
  `render_site.py --check` and `docs_links.py` against the patched worktree.
- **(c) Fixture includes the fault?** Not applicable (no fixture). The real patched files
  were checked.

## Commit-readiness

The target has no Markdown formatter hook. `git diff --check` reports no whitespace
errors, and the docs-check workflow's checkers pass.

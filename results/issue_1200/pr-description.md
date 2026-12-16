## Summary
**User impact:** a fix to pdca-harness does not reach your project until you run
`copier update` there and merge the changes to the harness's own source code,
which you are never meant to edit. Until then you keep running the old
behaviour.

This PR adds draft proposal 0009: install pdca-harness from PyPI by default, so
harness fixes arrive as a package upgrade, and keep today's Copier rendering as
an explicit "eject" for projects that want to own the source. It is a proposal
only: merging it changes no behaviour, and the maintainer can still accept,
rescope or withdraw it.

Reported in [#1200](https://github.com/eduralph/pdca-harness/issues/1200),
part of [#1118](https://github.com/eduralph/pdca-harness/issues/1118).

## What to look at
The new file is
`docs/design/proposals/draft/0009-installable-package.md`, plus one row in the
proposals index. The choices most worth your opinion:

- **The default install is an ordinary user install,** with no `sudo`. It
  detects accidental or unofficial changes to the package, but cannot stop a
  deliberate one by an agent able to write there. Operators who need prevention
  opt into a service-account or root-owned install.
- **A package that cannot be verified does not run.** A missing or unreachable
  hash record stops model runs in every install mode, including when offline,
  unless the implementation finds a safe way to use a stored copy.
- **Only Linux is supported for the package** until release CI covers more;
  other hosts stay on the eject path.
- **Publishing needs a release tag and two maintainer approvals** per release.

**One gap in the graduation criteria.** The release tests run before the hash
record is published, so they cannot show that an operator's ordinary install
from PyPI verifies and passes. The draft has no criterion for that. Proposed
addition: after the first final release, an operator install from PyPI verifies
against the published record and passes.

The issue's description predates several of these decisions; they are recorded
in
[this comment](https://github.com/eduralph/pdca-harness/issues/1200#issuecomment-7757198899).

## Root cause
The driver is Copier template content (`copier.yml:13`), rendered into every
instance and updated there by merge (`docs/10-upgrading-an-instance.md:18`).
ADR-0007 chose this because a library dependency could not ship prompts, hooks,
CI files and docs; the draft argues a wheel can carry them as data.

## Fix
Adds draft proposal 0009 and its index row. The draft covers:

- package by default with an explicit eject, superseding ADR-0007 in part once
  accepted;
- install modes, tamper detection against a hash record on the tag's immutable
  GitHub release, and confinement by mode;
- the supported platforms and release test suites;
- PyPI names, trusted publishing, version mapping and release candidates.

Extension points, instance files, schema migration and moving existing
instances are left to the companion draft in
[#1201](https://github.com/eduralph/pdca-harness/issues/1201). No code,
packaging, workflow or ADR is changed.

## Verification
- **Claim:** the draft and its index row are in place, under a free number.
- **Checked:** `docs/design/proposals/README.md:28`, directly after the 0007
  row. 0009 is used because open PR #1199 takes 0008.
- **Claim:** the draft's statements about today's harness are accurate.
- **Checked:** its `path:line` citations were compared with `main` at `3192c44`,
  including `copier.yml:13` and `:90-97`,
  `template/src/pdca_harness/leaves.py:668-670` and `:6288-6301`, and
  `.github/workflows/render-check.yml:26` and `:38`. One imprecision remains:
  in Security impact, the citation `10-quality-risks-glossary.md:46-47` is
  supported by line 46 only.
- **Claim:** the docs still build and link correctly.
- **Checked:** `docs/publishing/tools/lint_docs.py` and `render_site.py --check`
  pass, and the tracked-file link check found no broken links.
- **Test:** none added, since this is prose only. The existing root and driver
  test suites pass. Whether the decisions are sound is for review by reading.

Fixes #1200

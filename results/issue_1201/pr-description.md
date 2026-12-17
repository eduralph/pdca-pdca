## Summary
**User impact:** if pdca-harness becomes an installed package, nothing yet tells
you what your project still holds, how to adapt the harness without forking it,
what an upgrade may rewrite, or how to move an existing project over without
losing your own changes.

This PR adds draft proposal 0010, which answers those questions and is the
companion to draft 0009 (the package-by-default decision). It is a proposal
only: merging it changes no behaviour, and the maintainer can still accept,
rescope or withdraw it.

Reported in [#1201](https://github.com/eduralph/pdca-harness/issues/1201),
part of [#1118](https://github.com/eduralph/pdca-harness/issues/1118).

**Merge order:** this branch is stacked on
[#1206](https://github.com/eduralph/pdca-harness/pull/1206), which adds 0009
(d8e508607fc1a5d2de6d7f0bd9e735df55daa416). Until that merges, this PR also
shows 0009's change. Merge #1206 first, using merge commits. Open PR #1199
(proposal 0008) edits the same index table, so whichever merges later needs a
one-line rebase.

## What to look at
The new file is
`docs/design/proposals/draft/0010-installable-package-instance.md`, plus one row
in the proposals index. The choices most worth your opinion:

- **Adapting without a fork** is limited to config, overlays on three kinds of
  text, and the project's own scripts and code. The safety guards take no
  overlay.
- **Upgrades are explicit.** Package files change only when you run `pdca sync`,
  and no model step starts while they are out of step.
- **Moving an existing project refuses rather than overwrites.** Changed files
  have to be dealt with first.
- **The move's success check has a stated limit.** It reads only some of your
  project's commands, so one outside that set can still fail afterwards.
- **Some checks are off for a while during a move.** A command the move would
  break is removed first and added back after. Any cycle run in between goes
  without it.

## Root cause
Today one Copier render both puts the files in a project and keeps them up to
date through `copier update`'s three-way merge
(`docs/10-upgrading-an-instance.md:5-8`, `:47-58`). Draft 0009 removes that
render for package installs and leaves the project side to a companion draft.

## Fix
Adds draft proposal 0010 and its index row. The draft covers:

- extension points: `pdca.toml` config, overlays and project-owned code, and
  what still requires an eject;
- every `template/` entry classed as package-owned, shipped in the package,
  project-owned, merged or dropped, with `pdca init`, `pdca sync` and a `doctor`
  drift check;
- filling in files without Jinja, as a pure function of the package version,
  the project's answers and its overlays;
- a versioned `pdca.toml` schema with a migration command;
- moving a rendered project onto the package, and recovering from that move.

Parameter syntax, the schema number's form, a custom command name and where
overlays live are left open with options and a leaning. Mechanism details are
listed under "Deferred to implementation". No code, packaging, workflow or ADR
is changed, and 0009 is not edited.

Two points to pick up when the move is implemented. The check on which `pdca`
command a project resolves happens at migration time, so a later run with a
different `PATH` could still reach the old launcher. The graduation criteria
also have no test case yet for an old launcher named `pdca`.

## Verification
- **Claim:** the draft and its index row are in place, under a free number.
- **Checked:** `docs/design/proposals/README.md:29`, directly after the 0009
  row. 0008 is taken by open PR #1199.
- **Claim:** each of the four points has a decision and what it must guarantee.
- **Checked:** in
  `docs/design/proposals/draft/0010-installable-package-instance.md`, extension
  points `:46-88`, instance files and drift `:90-202`, schema `:204-234`, and
  migration `:236-322`.
- **Claim:** the move's success guarantee does not let a leftover `pdca`
  launcher from the old render pass as the installed one.
- **Checked:** same file, `:272-279`, against
  `template/scripts/bootstrap-tools.sh:88`. A rendered editable install with
  its source moved aside failed `pdca contribcheck --help` when its launcher
  came first on `PATH`, and passed with the packaged one first.
- **Claim:** the docs still build and link correctly.
- **Checked:** `docs/publishing/tools/lint_docs.py` and `render_site.py --check`
  pass, and the tracked-file link check found no broken links. Breaking the
  link to 0009 on purpose made the render check fail.
- **Test:** none added, since this is prose only. The existing root and driver
  test suites pass. Whether the decisions are sound is for review by reading.

Fixes #1201

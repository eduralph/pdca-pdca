# Build notes — issue 1118 / installable-package-proposal

## What the patch is

Docs only, against eduralph/pdca-harness @ main, base `3192c44` (the worktree HEAD):

- new `docs/design/proposals/draft/0008-installable-package.md` (449 lines), built from
  `docs/design/templates/proposal.md`. Frontmatter is `type: proposal`, `status: draft`,
  `author: Eduard Ralph`, the #1118 tracking issue and `created: 15.12.2026 01:35`. It has
  the template's seven sections, plus the template's blockquote, as the 0006 peer does
  (`docs/design/proposals/draft/0006-least-privilege-agent-identity.md:1-17`).
- one index row in `docs/design/proposals/README.md` after the 0007 row (new line 28),
  in the same shape as the 0006 row (`docs/design/proposals/README.md:26`).

**Numbering:** 0008 was free on the base (`docs/design/proposals/{draft,accepted}/` hold
0001–0007), so 0008 is used throughout.

## How each criterion is met

1. The file and frontmatter are as above.
2. Sections: Motivation, Design, Alternatives considered, Graduation criteria, Security
   impact, Backward compatibility, Open questions.
3. Design has `### 1.` to `### 7.`, one for each #1118 item and in its order. Each one
   states a decision. What is left open is listed under Open questions with its options:
   two template sources or one, the `cli_name` shim, where the manifest lives, the `pdca`
   alias name, and how long the eject is supported.
   - Item 2's table covers every top-level `git ls-tree HEAD template/` entry (26 entries,
     with `.claude/`, `scripts/` and `docs/` broken out into their files).
   - Item 2 decides how files are parameterized without Jinja: a runtime config lookup
     plus a one-time pass that re-templates the sources as `string.Template`.
   - Item 7 decides the version source (written into the release commit) and what
     happens to `cli_name` and `project_license`.
4. The index row is present.
5. The docs checks pass on the patched worktree:
   - this instance's T2 `engine/scripts/run-docs-check.sh` reported
     `PDCA-EVIDENCE: docs lint clean, site render + link audit clean` (77 pages, and the
     link audit was OK). The baseline before the patch was also clean, with 76 pages;
   - the target's other docs-check.yml steps were run by hand:
     `.github/docs-check/docs_links.py` reported 0 broken links out of 724 and
     `adr_index.py` reported 0 problems. The checkers' own unittest passed.

   Note: `docs_links.py` scans only tracked files (`git ls-files`). Before the new file was
   staged with `git add -N`, it reported the index row as a broken link. CI sees the
   committed file, so this is not a real failure, but it is worth knowing if a gate runs
   the checker on an unstaged worktree.
6. The Security impact section is prose, in the style of 0005 and 0006. It covers three
   inputs: the PyPI package, the release workflow with OIDC trusted publishing, and package
   files that live outside the instance. It does not cite `.oss-scanner/threat_model.md`,
   and no threat-model file is touched. It points at architecture §8.10, the same way 0006
   does.

## Facts and their sources

Every claim about today's harness has a `path:line` citation in the proposal. I checked
each one on `3192c44`. These are the ones I corrected while writing:

- `builder.md.jinja` uses `{{ project_name }}` on line 4, not line 3.
- `pdca.toml.jinja` is 1,280 lines (`wc -l`).
- The Do sandbox refusal is at `template/pdca.toml.jinja:581-582`.

Facts that differ from the brief, or that it did not give:

- **`tests/`:** the brief listed `tests/ (the root suite)` among the `template/`
  entries. `template/tests/` is the offline driver suite, which is rendered into every
  instance (`docs/design/architecture/07-deployment-view.md:45`). The root suite is
  repo-root `tests/`, which is not rendered. The table classifies `template/tests/` as
  dropped from instances. The root suite appears in the test matrix (section 5).
- **`doctor`:** it has no Copier or version drift check today (a grep of `doctor.py` for
  "copier" or "_commit" finds nothing). `drift.py` is about bundle patches against a
  base, so it is not the precedent. The proposal adds a new `harness-sync` row.
- **The guard copy:** the driver already copies `builder_guard.py` into the Do output
  directory (`template/.claude/agents/builder.md.jinja:16-21`). I cite this as
  precedent for hooks that live in the package.
- **PyPI names:** I re-checked them today. `pdca-harness`, `pdca_harness` and `pdca`
  all returned 404 from `https://pypi.org/pypi/<name>/json`, so item 7 keeps them as
  free.
- **#1058 and #1079:** `gh` is not authenticated in this sandbox, so I could not
  re-check the status of these issues. I used the brief's description ("open"), which
  Plan checked on 2026-12-15. The proposal claims nothing about how #1058 is
  implemented, only that it is open.
- **The v0.60.0 instance fact:** dropped, as the brief asks. The proposal names no
  version for pdca-pdca.
- **The Makefile correction:** this is carried in item 7, "Host tooling", citing
  `copier.yml:13` and `template/Makefile:77`. The argument it makes instead is that the
  tooling needs no Make (`template/scripts/install.ps1:1-4`) and ships at the same
  version as the driver.

## Design choices and what I ruled out

- **Parameterization:**
  - Chosen: a runtime lookup from `pdca.toml [project]`, plus `string.Template` for the
    few values a written file must carry.
  - Ruled out: keeping Jinja. It is a runtime dependency, which ADR-0008 forbids.
  - Ruled out: pre-rendering Jinja at build time. Values such as `project_name` differ
    per instance, so a build-time render cannot fill them.
  - The cost of the chosen option is a second template source for the eject. I named
    this cost and listed it as an open question.
- **Version source:**
  - Chosen: write the version into the release commit, and have the workflow check it
    against the tag.
  - Ruled out: setuptools-scm. ADR-0008:29-30 does not strictly forbid a build-time
    plugin, so the decision rests on the extra supply-chain input. The same argument is
    made in the document.
- **Schema:**
  - Chosen: versioned, with `pdca migrate`.
  - Ruled out: strict backwards compatibility, because keys move between releases.
  - `pdca migrate` prints a `difflib` diff because `tomllib` cannot write TOML.
- **Alternatives:** I chose (b) over (c). (c) would still ship agents, hooks and `PCDA/`
  through `copier update`.

## Refute-your-own-test (a/b/c)

No test file. The brief names none: the deliverable is docs only, and C4 is 77 /
PDCA-UNVERIFIABLE by design (brief, Falsifiability).

- **(a) Genuine red?** Yes, for the machine-checkable part (criterion 5).
  `docs_links.py` reported `broken link: draft/0008-installable-package.md` while the
  index row pointed at a file git did not know about. A wrong relative link in the
  proposal would make `render_site.py --check` fail in the same way.
- **(b) Production path?** Yes. These are the target's own checkers, run from the
  patched worktree. The instance's T2 script calls them by path, with no
  re-implementation.
- **(c) Fixture includes the fault?** Yes. The checkers scan the real patched tree,
  with the new file and the index row in it.

Criteria 1–4 and 6 are judged by reading at sign-off, as the brief says.

## Commit-readiness

The target's `.pre-commit-config.yaml` runs a forbidden-file check and gitleaks. Neither
filename matches the forbidden pattern, and `gitleaks stdin` found no leaks in either
file. The changed lines have no trailing whitespace. Long lines occur only in Markdown
table rows, as in the existing index.

The new file was staged in the worktree with `git add -N` so that `docs_links.py` would
see it. `patch.diff` is `git diff -- docs` and was checked with `git apply --check -R`.
Nothing was committed or pushed, and no PR was opened.

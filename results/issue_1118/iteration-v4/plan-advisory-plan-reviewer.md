# Plan review — issue 1118 / installable-package-proposal

I tried to fault the framing and could not. The issue body itself says "A proposal comes first; this is not a PDCA brief", and the human decision ("option a") makes a docs-only draft the right deliverable. I checked these against the target at `3192c44` and they hold: the proposal numbers (0001–0007 are taken, so 0008 is free), the template sections (`docs/design/templates/proposal.md:19-46`), `copier.yml:13` `_subdirectory: template`, `template/Makefile:77-78` `sandbox-install`, `template/pyproject.toml.jinja:6` `{{ project_slug }}-pdca-harness`, `dependencies = []`, the absence of a release workflow, ADR-0016:27 "Instances are not pinned", and `leaves.py` at 11,797 lines. The findings below are gaps in what the brief tells Do. Each one is something the planner can fix in the brief.

- NEEDS-HUMAN — **The brief says the item-2 list is complete, but it is not, so criterion 3 cannot be checked as written.** The Design section says the proposal "must classify every one" of the files the render writes, and it lists them from "`git ls-tree origin/main template/`". `template/` holds more than that list:
  - `src/pdca_harness/` and `pyproject.toml.jinja`;
  - `tests/` (the whole root suite) and `examples/toy`;
  - `docs/fork-discipline.md.jinja` and `docs/principles.md.jinja` (the brief names only INTEGRATION);
  - `README.md.jinja`, `CONTRIBUTING.md.jinja`, `LICENSE`, `NOTICE.jinja` and `DCO`;
  - `scripts/checks/`, `scripts/size-calibrate` and the Copier answers file.

  A reviewer reading "classify every one" against the brief's list would pass a proposal that never says what happens to the vendored `src/` and `tests/`. Those are the core of the package-versus-render question. The brief should list the full set, or narrow the criterion to "every file in this list".

- NEEDS-HUMAN — **The brief does not mention that the instance files are Jinja templates, and that collides with the ADR-0008 constraint it does cite.** The agents ship as `template/.claude/agents/*.md.jinja`. They use `{{ project_name }}` (9 times), `{{ cli_name }}`, `{% if ship_merge_guard %}` and `{% include "template/agents/…" %}`. `CLAUDE.md`, `AGENTS.md`, `pdca.toml` and `docs/INTEGRATION.md` are `.jinja` too. A stdlib-only package (ADR-0008, `dependencies = []`) cannot run Jinja for `pdca init`/`pdca sync`. So item 2 hides a design decision the brief never asks for: how the files are parameterized without Copier or Jinja. Options include `string.Template`, a re-templating pass, or a runtime config lookup instead of render-time values. The brief should add this to item 2 so the proposal makes the call or lists it as an open question.

- NEEDS-HUMAN — **Item 7 misses two facts in the same file it cites.**
  - `template/pyproject.toml.jinja:7` has a static `version = "0.1.0"`. Mapping `vX.Y.Z` tags to versions needs a versioning source (for example a build-time tag-derived version, or a version written into the release commit). The brief never raises this.
  - `:17` `{{ cli_name }} = "pdca_harness.cli:main"`: the console-script name is a per-instance Copier answer. A single PyPI wheel has one entry-point name, so the proposal has to say what happens to `cli_name`, and likewise to `project_license`.

  The brief asks only to "name what changes there" for the distribution name.

- NEEDS-HUMAN — **The machine check in criterion 5 is named after a script the target does not have.** The Falsifiability and Test-file lines point to "T2 `engine/scripts/run-docs-check.sh`". The target has neither `engine/scripts/` nor any `run-docs-check` file; the only gate script is `template/engine/scripts/run-verify.sh`. The script is presumably a gate in the pdca-pdca instance, and "INTEGRATION §4" also lives in the instance, so neither can be checked from `$PDCA_TARGET`. The brief should say where the script lives, or name the target-native equivalent: `.github/workflows/docs-check.yml:41,44` (`lint_docs.py`, `render_site.py --check --out ./build`), plus the base-version checker runs at `:63-83`. Otherwise the one falsifiable criterion rests on something Check may not find.

- NEEDS-HUMAN — **A small correction of the issue is not addressed.** The issue's Why bullet says "pdca-pdca is rendered from v0.59.0". The brief corrects that to v0.60.0, citing pdca-pdca `a216e6f`, which is not visible from the target. The brief also tells Do to cite path:line on the target for every factual claim. Either let Do cite the instance commit explicitly, or drop the version number from the Motivation. As written, the two instructions conflict.

What I could not fault:
- **Repo and branch:** `eduralph/pdca-harness @ main` resolves at `3192c44`.
- **Dependencies:** none declared, and none needed.
- **Scope:** one draft plus one index row is a single logical change. The out-of-scope list correctly excludes an ADR, edits to ADR-0007 or to accepted proposals, and code.

<!-- pdca:leaf-complete -->

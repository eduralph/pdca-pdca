# Plan cases — advisory review of `installable-package-proposal` (#1118)

I listed these dimensions: (1) the deliverable file and its number; (2) the index row; (3) the template's sections, including Security impact; (4) the facts the proposal must cite, as they stand on `main` when Do runs; (5) the docs checkers' result. This is a docs-only brief with a single path. It adds no hold, carry, refuse, merge or recover behaviour, so most dimensions have only one cell, and the brief covers it (criteria 1–5). It says "Cases: none: one path (a document)", and that is mostly fair. Three cells are still unsaid:

- NEEDS-HUMAN — **The brief has no default rule for a fact that has drifted since Plan.** The brief pins its facts to `origin/main` (`3192c44`), and Do must "cite path:line on the target branch for every factual claim". Several of those facts can change before Do runs:
  - "`pdca-harness`, `pdca_harness` and `pdca` are all unregistered on PyPI as of 2026-12-15";
  - "#1058, open, Milestone 0.61.1" and "#1079 (open)";
  - "No release workflow exists in `.github/workflows/` today";
  - the list of rendered files from `git ls-tree origin/main template/`;
  - pdca-pdca "runs v0.60.0".

  The brief does not say what Do does if Do's base differs from `3192c44`. The options are: cite the current state, keep the Plan-time fact with its date, or hold. I suggest one sentence: "a fact that differs on Do's base is stated as of Do's base with its path:line; if a name is no longer free on PyPI, the item becomes an Open question; it never blocks."

- NEEDS-HUMAN — **The number 0008 may be taken by the time this lands.** The brief's evidence is "Numbers 0001–0007 are taken, so 0008 is the next free one" and "Open PRs: none". ADR-0018 says numbers are "never reused" (`docs/design/adr/0018-proposal-and-spec-process.md:31-32`), and the index ends at 0007 (`docs/design/proposals/README.md`, 0007 row). Criteria 1 and 4 hard-code `0008`. The ordering note lets this bundle "share any wave", so another bundle or PR could also claim 0008 before merge. The brief does not say whether Do renumbers to the next free number, which would change criteria 1 and 4, or holds. This is unlikely, but the brief should say which rule applies.

- NEEDS-HUMAN — **The template's Security impact section points at a threat model that is not in the repo, and the brief's scope does not settle it.** Criterion 2 requires the Security impact section. The template tells the author: "Which untrusted inputs from `.oss-scanner/threat_model.md` does this touch? … Update the threat model in the same change if so" (`docs/design/templates/proposal.md`, Security impact section). No such file is in the repo: `git ls-files | grep -i threat` returns nothing. This proposal clearly adds new trusted or untrusted inputs: a PyPI-published package, a release workflow with OIDC trusted publishing, and package files that live outside the instance (item 4). Scope says "the draft proposal 0008 and its index row, and nothing else", but the out-of-scope list does not name the threat model. So Do has to pick one of three courses: create or update a threat model (scope creep), cite a missing path (it is a dotfile path, so it may slip past `render_site.py --check`), or just describe the inputs as the peers do (`0006-least-privilege-agent-identity.md:1245-1251` and `0005-disposable-job-vm.md:308-314` describe them in prose and do not cite the file). The brief should state the third course explicitly: "Security impact describes the new inputs in prose, as 0005 and 0006 do; no threat-model file is created or edited in this cycle."

Everything else is covered:
- The frontmatter values are set out in criterion 1.
- The sections match the template; I checked `docs/design/templates/proposal.md`.
- The format of the index row is copied from 0006.
- `docs-immutability` allows new documents and index edits (ADR-0018 `:65-70`).
- ADR-0007, the accepted proposals, code, `pyproject.toml`, `copier.yml` and workflows are explicitly out of scope.

<!-- pdca:leaf-complete -->

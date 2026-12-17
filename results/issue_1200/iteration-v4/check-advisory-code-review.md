# Advisory code review: proposal 0009 (installable package)

Scope: a docs-only patch. It adds `docs/design/proposals/draft/0009-installable-package.md` and one index row in `docs/design/proposals/README.md:28`. For a design draft, my lens covers two things: wrong factual citations, and internal contradictions or overclaims the draft introduces. Reuse and efficiency do not apply. I followed the brief's severity rule: only P0/P1 findings get an `[impl]` tag.

**Result: no P0/P1 findings.** I checked every path:line citation about today's harness against the target, and each one matches what the draft says. The checked citations are:

- `copier.yml:13`, `:90-97`
- `template/pyproject.toml.jinja:1-17`
- ADR-0007 `:13-15`, `:21-22`, `:29-30`; ADR-0008 `:19-22`; ADR-0016 `:27`, `:34-36`; ADR-0018 `:4`, `:30-45`; ADR-0019 `:21-33`
- `leaves.py:664`, `:668-678`, `:693-718`, `:4532-4537`, `:6288-6301`, and its length of 11,797 lines
- `guard.py:56`
- `template/Makefile:16`, `:53-61`, `:77-78`; `install.ps1:1-14`; `bootstrap-tools.sh:79-88`; `install-leaf-sandbox.sh:36`
- `render-check.yml:26`, `:38`, `:49-61`; `tests/test_workflows.py:1-13`, `:79-83`; `tests/test_update_compat.py:55-69` (`--merged HEAD` does return a tag on HEAD itself)
- `scorecard.yml:23` and `triage-priority.yml:87`, which are the only `id-token: write` users
- `0006-…md:510-524`
- `10-quality-risks-glossary.md:20`, `:26-29`, `:46-47`
- `docs/10-upgrading-an-instance.md:18`, `:87-101`; `docs/04-do.md:1220-1222`; `docs/03-plan.md:622-623`; `docs/05-check.md:1039-1040`

The companion is referred to only through the #1201 issue link. The index row sits directly after the 0007 row. `T2-docs` and the gating `host-ci-docs` both pass.

The advisory notes below are deferred to implementation and carry no tag:

- P2 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:155-156` vs `:149` and `:446`. Item 5 ties eject support to the Python versions that suite 1 runs on, and today that is only 3.12 (`.github/workflows/render-check.yml:38`). The template, however, declares `requires-python = ">=3.11"` (`template/pyproject.toml.jinja:10`), and the draft itself says `:303`. Under the draft's own invariant, a rendered instance on 3.11 becomes formally unsupported. That conflicts with "with today's confinement and support" (`:149`) and "keep working unchanged" (`:446`). Two fixes would work: add 3.11 to suite 1's matrix, or say in Backward compatibility that the eject's support floor is whatever suite 1 runs.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:206-207` claims that the suites "exercise the sdist too" because the wheel is built from it. That proves only that the sdist builds on the release runner, and only for the wheel that runner built. The suites do not test an sdist built on another host. This does no harm under the decided wheel-only default install (`:126-127`). Tightening the wording to "the sdist is the wheel's only build input" would stop the claim from reading wider than its evidence.
- P3 (deferred to implementation): `docs/design/proposals/draft/0009-installable-package.md:310`. "`doctor` warns when an instance is behind" the newest final means `doctor` now has to read the PyPI index. That is a new network input for a health check. ADR-0008 allows it through `urllib`. The draft does not say whether `doctor` fails open when the index cannot be reached. The rubric's rule is "a gate … fails closed; an optional input degrades with a warning", so this row should be named as the optional, warn-only kind. It could go in the deferred list.

<!-- pdca:leaf-complete -->

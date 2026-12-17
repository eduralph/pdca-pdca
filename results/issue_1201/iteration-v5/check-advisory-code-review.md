# Advisory code review — issue_1201 (proposal 0010, docs only)

Lens: correctness defects the patch introduces, plus reuse and simplification. The patch is
docs only: a new draft `docs/design/proposals/draft/0010-installable-package-instance.md`
and one index row. "Correctness" here means: the cited lines say what the draft claims, the
links resolve, and the draft's own decisions agree with each other. Severity follows the
brief's rule (`brief.md:101-120`): this cycle handles only P0 and P1, and a P2 or P3 note
carries no `[impl]` tag.

## Findings

- P2 (deferred to implementation) — The success check treats a command named `pdca` as
  safe, but the draft's own note says a migrated instance can still hold a broken `pdca`.
  - The exemption is at `docs/design/proposals/draft/0010-installable-package-instance.md:294-295`.
    It assumes `pdca` is "the installed package's one console script after the move".
  - `cli_name` defaults to `pdca` (`copier.yml:90-93`). The rendered install puts that script
    in the instance's `.venv` (`template/pyproject.toml.jinja:16-17`, `template/Makefile:16`).
    It belongs to a different distribution, `{{ project_slug }}-pdca-harness`
    (`template/pyproject.toml.jinja:6`), which has the same import name, `pdca_harness`.
  - The draft's last Deferred bullet (`…-instance.md:602-604`) says this script "stays in the
    instance's `.venv` … and stops working once `src/` is removed".
  - So the stock T4 row `pdca contribcheck` (`template/pdca.toml.jinja:1228`) can pass the
    success check and then fail on its next run. That depends on whether the operator's
    `PATH` finds `.venv/bin` first. `:300-301` puts programs found through `PATH` outside
    the guarantee, so the draft as a whole stays consistent. But the reason given at `:294`
    is not true by itself.
  - A one-line fix, if the human wants it now: qualify the exemption, for example "unless
    that name is `pdca` and resolves to the installed package". Or add the shared-venv case
    (two distributions that both provide `bin/pdca` and `pdca_harness`) to the `cli_name`
    Deferred bullet. I do not tag this `[impl]`: it is about mechanism, and the brief defers
    such points.

## Citations checked (no defect)

I spot-checked the citations the Item 6 rework added or changed against `$PDCA_TARGET`. Each
one says what the draft claims:

- `gates.py:243` (gate rows run with `cwd=cfg.root`), `:694-696` (`host_ci` rows run from the
  patched tree) and `:1048` (`shell=True`);
- `template/Makefile:16`, `:24-25`, `:53-61` and `:85-95`;
- `template/pdca.toml.jinja:1136` and `:1228`;
- `doctor.py:1126-1130`, `cli.py:28-40` and `config.py:1038-1046`;
- `template/README.md.jinja:44-46` and `:108-110`, and `template/.gitignore.jinja:5`;
- `leaves.py:6175-6180`, and `test_builder_sandbox_claude.py:1070-1071` and `:1230-1232`;
- `guard.py:56-59`, and `copier.yml:33-54` and `:237-239`;
- `docs/10-upgrading-an-instance.md:34`, `:39`, `:53-57` and `:116-120`;
- ADR-0008 `:21-22`, ADR-0016 `:27` and `:34-36`, ADR-0018 `:4` and `:36-38`;
- architecture §10, `:26` (Q7) and `:29` (Q10).

The relative link `0009-installable-package.md` resolves on the base. The ADR links resolve
too, including `0019-supersession.md`. The index row sits directly after the 0009 row, in
the table's existing shape (`docs/design/proposals/README.md:29`).

## Reuse and simplification

Nothing to raise. The draft reuses existing mechanisms rather than inventing new ones:
Copier's `_exclude` conditionals for rows, `doctor`'s `notes_cmd` resolution for matching
commands, and 0009's tamper-row stop for the drift row. The brief sets the draft's length
and depth.

## Gates

- `host-ci-docs`, `T2-docs` and `T3-suite` pass (`gate-logs/`).
- C4 is `unverifiable` (exit 77), as the brief expects for a docs-only patch
  (`brief.md:57-59`). The human judges it by reading.
- T4 is deferred to publish.

Apart from the P2 note above, I found no correctness defect the patch introduces.
<!-- pdca:leaf-complete -->

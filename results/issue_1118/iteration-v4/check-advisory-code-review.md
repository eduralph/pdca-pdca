# Advisory code review: issue 1118, draft proposal 0008 (round 4)

Lens: correctness defects the patch introduces, plus reuse and simplification. This patch is docs only: a new draft proposal and one index row. So "correctness" here means the proposed design as written. I checked every factual citation I sampled against `$PDCA_TARGET` (base `3192c44`) and each one holds:

- `config.py:773-778`, `config.py:744-751`, `config.py:903`
- `leaves.py:138-177`, `:193-200`, `:668-718`, `:6165`/`:6173`, `:8081-8088`
- `cli.py:28-40`, `doctor.py:741-753`
- `check-gates.yml.jinja:29-32`, `Makefile:24-25,77`
- `copier.yml:90-97,165-168`
- the 15 `cli_name` files (four of them role bodies), the 31 `{% %}` tags in `pdca.toml.jinja`, 45,944 driver lines and 11,797 lines in `leaves.py`

The index row in `docs/design/proposals/README.md:28` matches the shape of the 0006 row. The classification table in §2 covers every top-level entry of `git ls-tree HEAD template/` and every entry under `template/.claude`, `template/scripts` and `template/docs`.

Findings:

- NEEDS-HUMAN [impl] — The `python -m` re-gate can be shadowed by a root-level `pdca_harness/`. This breaks "the re-gate runs the build the instance reviewed". The details:
  - `docs/design/proposals/draft/0008-installable-package.md:185` runs the gates as `python -m pdca_harness.cli gates --working-tree` from the checkout root.
  - `-m` puts the current directory first on `sys.path`.
  - The layout probe at `:176-183` looks only at `src/pdca_harness/`. A tree that has `pdca_harness/__init__.py` at the repo root, plus a manifest, is therefore classed as packaged. The probe installs the wheel, and `pdca sync --check` passes, because it runs through the console script, whose `sys.path[0]` is the venv `bin/`. The gates then import the tree's own `pdca_harness`, not the digest-checked package.
  - The "running driver" test at `:448` would catch this, but it is stated only for `doctor` and before a leaf launches (`:428`). `gates` launches no leaf.

  Fix: have the shared workflow run `python -P -m pdca_harness.cli` (or `-I`). `-P` is available because `requires-python = ">=3.11"`, per `template/pyproject.toml.jinja:10`. Alternatively, have the layout probe fail on a root-level `pdca_harness/`. Section 5's **re-gate** leg (`:513-516`) should add that tree as a case.
- NEEDS-HUMAN [impl] — The proposal does not say how the move to `string.Template` handles the literal `$` already in the files it converts:
  - `docs/design/proposals/draft/0008-installable-package.md:207-212` re-templates the wrappers, bodies, the `CLAUDE.md` block and the skeletons to `string.Template` (`$project_name`).
  - Those sources already contain literal `$identifier` text: `$PDCA_WORKTREE` and `$PDCA_DO_OUTPUT` (`template/agents/builder.md.jinja:46-47`), `$CLAUDE_PROJECT_DIR` (`template/.claude/agents/builder.md.jinja:18-20`), and 24 `$`-bearing lines in `template/pdca.toml.jinja`.
  - `Template.substitute` raises `KeyError` on each of these. `safe_substitute` leaves a misspelled `$cli_nmae` in place without any error.
  - The driver also substitutes into an inline leaf's body at launch (`:203-206`). An instance-authored overlay goes through the same path, so the rule has to cover overlays too.

  Fix: pick one rule and state it, for example "every literal `$` is escaped as `$$` in package sources and overlays, and fill-in uses `substitute`", or "`safe_substitute`, plus a build check that no `$name` outside the answer set is left". The equivalence test only catches this for package files, not for overlays.
- P3 (advisory, no action required): the **Integrity** check at `docs/design/proposals/draft/0008-installable-package.md:406-409` compares only the files that `RECORD` lists. It cannot see a file *added* to the package, such as a new `pdca_harness/*.py` or a `.pth` dropped into `site-packages`, which runs at interpreter start. Today the writability row fails on every host, so this does not matter yet. It matters in the case the Open questions contemplate (`:883-888`), where the location rule alone protects the package. A one-line addition would close it: "a file under `pdca_harness/` (outside `__pycache__/`) that `RECORD` does not list fails".
- P3 (reuse): the writability and ownership test that §4 describes at `:393-398` and `:422-426` already exists as `_root_owned_unwritable` (`template/src/pdca_harness/leaves.py:668-678`), which is symlink-refusing, uid 0, not group/other-writable, and fails closed. The implementation slice should reuse it, or move it to a shared module, rather than re-derive it for `package-confinement`. This is worth a sentence in the proposal so that the slice starts from it.

I found no other correctness or reuse issues within the diff. The round-3 carry-forward items each have text in the draft: the shim and wrapper rows (`:166-167`), the bundle root in the refused set (`:386-391`), the answers-file exemption (`:559-564`) and the pre-packaged `schema` path (`:335-343`).

<!-- pdca:leaf-complete -->

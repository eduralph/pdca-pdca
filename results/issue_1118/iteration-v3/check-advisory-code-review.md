# Advisory code review: issue 1118, draft proposal 0008 (installable package)

The patch is docs only: a new draft proposal and one index row. So "correctness" here means
the proposal's own design: its internal consistency, and whether its claims about today's
harness match the target. I checked the classification table against
`git ls-tree HEAD template/` and the entries under `.claude/`, `scripts/` and `docs/`; all 26
top-level entries and every sub-entry are classified. I also spot-checked the cited
path:line claims, which hold on the base: `families.py:15-16,161-162`,
`leaves.py:136-200,668-718,6165-6173,8081-8088`, `config.py:632,744-751,903,1038-1045`,
`copier.yml:33-34,49-54,90-97,109-116`, `doctor.py:741-753`, `template/pdca.toml.jinja:572-588`,
the counts of 15 `{{ cli_name }}` files, 31 `{% %}` tags, 1,280 lines and 11 wrappers, and
`template/Makefile:77`. The gates (`host-ci-docs` and T2 docs lint and link audit) pass. C4 is
77 by the brief's design. The index row mirrors the 0006 row.

The new file's line numbers below are those of
`docs/design/proposals/draft/0008-installable-package.md` as applied at `$PDCA_TARGET`.

- NEEDS-HUMAN [impl] — The `cli_name` shim breaks the proposal's own equivalence test.
  §7 says that for a namespaced `cli_name`, "`pdca init` can write a one-line shim,
  `<cli_name>`" (`docs/design/proposals/draft/0008-installable-package.md:519-520`). But that
  shim is not a row in §2's classification table. The equivalence test runs every answer
  condition both ways and fails on "Anything else, in either tree … a file that the table
  does not classify" (`:196-210`). `cli_name` is a Copier answer (`copier.yml:93-97`), so a
  matrix with a namespaced `cli_name` fails its own test. The same applies to the Makefile
  wrapper that `pdca init --with-makefile` writes "as an instance file" (`:139`, `:688`)
  while the table classifies `Makefile` as **dropped**. Neither file is in §7's wheel
  contents (`:559-576`) or in the table-driven build check (`:410-415`). Give the shim and
  the optional Makefile wrapper their own rows (class **instance**, conditional on the
  answer or flag), so that the table, the build check and the equivalence test still agree.
- NEEDS-HUMAN [impl] — `package-confinement` misses a bundle root that sits outside the
  instance. The Location rule says every non-builder role "writes into its bundle", but it
  refuses only "the whole instance root, every lane worktree and git directory, the shared
  object store, the Do output root and the temporary directory" (`:337-346`). It argues that
  the bundle root is "inside the instance root by default". Yet `bundle_root` can be any
  path: `root / paths.get("bundle_root", …)` returns an absolute value unchanged, and
  `PDCA_BUNDLE_ROOT` overrides it (`template/src/pdca_harness/config.py:775-778`). If an
  instance puts its bundles outside the root, those roles can write next to a package
  installed there, and this row passes. Add the resolved bundle root, after the env
  override, to the refused set. The row should then fail closed like the rest of it.
- NEEDS-HUMAN [impl] — The migration's answers-file comparison can stop a clean instance.
  §6 step 3 requires every rendered file under a **dropped** entry to be unchanged
  (`:461-464`), and Phase 2 removes "the answers file among them" (`:482-484`). But one
  hand-edit to `.copier-answers.yml` is documented: rewriting a relative `_src_path` to an
  absolute path or the template URL (`docs/01-render-and-integrate.md:23-30`,
  `docs/10-upgrading-an-instance.md:39`). A reference render's answers file records the
  source argument that the migration passed, so it can differ from the instance's file
  without any local change. The answers file is the input to step 2 and is dropped anyway,
  so step 3 should exempt it, or at least `_src_path`, from the unchanged rule.
- NEEDS-HUMAN [impl] — The fix named for a `pdca.toml` with no `schema` line can't work for
  the case it names first. §3 says such a file "predates the first packaged release" and
  names "the line that a render of the instance's own release writes" (`:295-299`). A
  release from before the first packaged one writes no `schema` line, so for that case the
  named fix produces nothing. The working path is in §6 step 1 (`:446-452`): `copier update`
  to a packaged release, then `pdca init --from-rendered`. Name it here, so that a pre-packaged
  instance whose operator runs the installed `pdca` gets a fix it can carry out.
- Reuse/simplification: nothing to raise. The proposal reuses existing mechanisms instead
  of inventing parallel ones: the guard-check shape in `doctor`
  (`template/src/pdca_harness/doctor.py:741-750`), the fail-closed root-owned check
  (`template/src/pdca_harness/leaves.py:668-718`) and the `config.py` root walk. Its single
  classification table feeds `init`, `sync`, `doctor` and the build check, which is the
  right way to avoid duplicated logic.
- Correctness of the rest: nothing else found on this lens. The round-2 carry-forward items
  are addressed in the text: merge parts are already in place before migration (`:485-493`),
  removal is file by file (`:483-486`), the digest covers wheel-only rows (`:362-373`), and
  `schema = CURRENT` survives migration (`:488-491`).

<!-- pdca:leaf-complete -->

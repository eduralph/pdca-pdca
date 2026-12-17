# Advisory code review — issue #1201 (proposal 0010, instance surface)

Scope: a docs-only patch (`docs/design/proposals/README.md` +1 row, new
`docs/design/proposals/draft/0010-installable-package-instance.md`). The "correctness" lens here
means two things: do the cited `path:line` facts hold on the target, and do the stated decisions
contradict each other or 0009? Severity follows the brief's rule (`brief.md:101-120`). Only a P0
or P1 gets `[impl]`. A P2 or P3 is an untagged advisory note.

**Result: I found no P0 or P1. Nothing here needs a rebuild or the human's adjudication.**

What I checked:

- **Citations.** I re-read about 40 cited `path:line` spans on `$PDCA_TARGET`. They include:
  - `leaves.py:150-157`, `:5447-5450`, `:8066-8081`;
  - `config.py:536-539`, `:903`, `:975-976`, `:1038-1046`;
  - `families.py:10-16`, `guard.py:56`, `cli.py:28-40`;
  - `copier.yml:33-54`, `:90-93`;
  - `docs/10-upgrading-an-instance.md:5-8`, `:34`, `:39`, `:47-58`, `:116-120`, `:147`, `:167-171`;
  - the template wrappers and role bodies (`builder.md.jinja:4`, `:10-22`, `:21`, `:25`, `:38-41`, `:46`);
  - `bootstrap-tools.sh:12-13`, `:22`, `:257-261`, `size-calibrate:591-592`, `pdca.toml.jinja:1136`;
  - ADR-0007 `:27-30`, ADR-0008 `:21-22`, ADR-0016 `:27`, `:34-36`, ADR-0018 `:4`, `:36-38`, and arch §10 Q7/Q10 (`:26`, `:29`).

  Each one supports the claim made from it.
- **Completeness of the classification table** (`0010-installable-package-instance.md:133-164`). I
  compared it with `ls -A template`, `template/.claude/*`, `template/scripts`, `template/docs` and
  `template/.github/workflows`. Every entry has a row, including the answers-file template and the
  conditional rows the brief requires.
- **0009 references.** Every section 0010 cites by name exists in
  `docs/design/proposals/draft/0009-installable-package.md`: "Core decision" `:47`, Item 4 `:76`,
  "Scope" `:112`, "Fitness to purpose" `:170`, Item 5 `:187`, suites 2/3, "Wheel contents" `:317`,
  "Instance surface" `:348-369`, alternative (c) `:379`. No decision from 0009 is decided again.
  The iteration-1 P1 is fixed: item 1 now lists artifact templates as a third overlay surface
  (`:73-77`), so the `templates/*.tpl` row (`:162`) and Security impact (`:352-357`) agree with it.
- **Internal consistency.** Four sets of rules agree with each other:
  - the drift invariant (`:182-192`);
  - the sync invariant (`:194-198`);
  - the migration invariant and its write list (`:238-255`);
  - the graduation criteria (`:316-329`).

  "Changed" is defined against the last package write for sync, and against the reference render
  for migration. Both are stated, and neither undercuts the other.
- **Gates.** `gate-logs/host-ci-docs.log` and `T2-docs` are green: lint OK, link audit OK. That
  includes the `../../architecture/…` link, which resolves to `docs/design/architecture/`.

Advisory notes (not gating, no rebuild):

- P2 (deferred to implementation) — **migration refuses on pdca-pdca's merge files.** pdca-pdca has
  almost certainly edited `.gitignore`, `CLAUDE.md` and `.claude/settings.json`. Under
  `docs/design/proposals/draft/0010-installable-package-instance.md:248-250`, each of those is
  refused. The documented way out (`:262-264`) has three steps: revert the instance lines, migrate,
  then re-add them. That round-trip is safe, but clumsy for the one instance that is meant to
  migrate. The Deferred list already holds the fix that would avoid it (`:461-462`, "accepts a
  merge file the operator split beforehand"). This note only flags that this item will probably
  need deciding before pdca-pdca can migrate cleanly.
- P3 — **wording.** `docs/design/proposals/draft/0010-installable-package-instance.md:28`: "Without
  the driver, that line is drawn anew." The driver stays; it is Copier's render that goes away.
  "Without the render" is probably what was meant.
- P3 — **citation range.** `docs/design/proposals/draft/0010-installable-package-instance.md:203`
  says "the loader reads every key with a default" and cites `config.py:630-692`. That span covers
  only the start of `Config.load`, up to the leaf parsing. The loader goes on past `:903` and
  `:975`, and 0010 itself cites those lines elsewhere. A wider range or a representative line would
  back "every key" more accurately.

Reuse, simplification and efficiency: nothing applies. The patch has no code, and the new index row
follows the existing row shape (`docs/design/proposals/README.md:29`).
<!-- pdca:leaf-complete -->
